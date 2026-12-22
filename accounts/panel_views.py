import csv
from datetime import timedelta
from functools import wraps
from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import Http404, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from .admissions_import import import_csv
from .models import (AdmissionRecord, User, Profile, Match, Message, Report, Block, normalize_adm, get_profile)
from . import chat


def staff_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *a, **kw):
        if not request.user.is_staff:
            raise Http404
        return view(request, *a, **kw)
    return wrapper


def real_users():
    return User.objects.exclude(username__startswith="DEMO/")


@staff_required
def dashboard(request):
    ru = real_users()
    today = timezone.localdate()
    days = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        days.append({"label": d.strftime("%d %b"), "n": ru.filter(date_joined__date=d).count()})
    mx = max([d["n"] for d in days] + [1])
    for d in days:
        d["pct"] = max(int(d["n"] / mx * 100), 3)
    stats = [
        ("Admission records", AdmissionRecord.objects.count(), "📋"),
        ("Registered students", ru.count(), "🎓"),
        ("Not yet joined", AdmissionRecord.objects.filter(registered=False).count(), "⏳"),
        ("Matches", Match.objects.count(), "💞"),
        ("Messages sent", Message.objects.count(), "💬"),
        ("Open reports", Report.objects.filter(status="open").count(), "🚩"),
        ("Banned users", ru.filter(is_active=False).count(), "⛔"),
        ("Joined this week", ru.filter(date_joined__gte=timezone.now() - timedelta(days=7)).count(), "✨"),
    ]
    return render(request, "panel/dashboard.html", {
        "stats": stats, "days": days, "recent": ru.order_by("-date_joined")[:8],
        "open_reports": Report.objects.filter(status="open").select_related("reporter", "reported")[:5]})


# ---------------- admissions ----------------
@staff_required
def admissions(request):
    q = request.GET.get("q", "").strip()
    st = request.GET.get("s", "")
    qs = AdmissionRecord.objects.all()
    if q:
        qs = qs.filter(Q(admission_number__icontains=normalize_adm(q)) | Q(full_name__icontains=q) | Q(course__icontains=q))
    if st == "reg":
        qs = qs.filter(registered=True)
    elif st == "open":
        qs = qs.filter(registered=False)
    page = Paginator(qs, 30).get_page(request.GET.get("page"))
    keep = request.GET.copy()
    keep.pop("page", None)
    return render(request, "panel/admissions.html", {
        "page": page, "q": q, "s": st, "keep": keep.urlencode(),
        "total": AdmissionRecord.objects.count(), "result": request.session.pop("upload_result", None)})


@staff_required
@require_POST
def admissions_upload(request):
    f = request.FILES.get("file")
    if not f:
        messages.error(request, "Choose a CSV file first.")
        return redirect("panel_admissions")
    if f.name.lower().endswith((".xlsx", ".xls")):
        messages.error(request, "That's an Excel file. In Excel use File → Save As → CSV UTF-8, then upload the .csv.")
        return redirect("panel_admissions")
    if f.size > 5 * 1024 * 1024:
        messages.error(request, "File too large (max 5 MB).")
        return redirect("panel_admissions")
    try:
        res = import_csv(f.read(), update=bool(request.POST.get("update")))
    except Exception as e:  # malformed file
        messages.error(request, f"Couldn't read that file: {e}")
        return redirect("panel_admissions")
    request.session["upload_result"] = res
    return redirect("panel_admissions")


@staff_required
@require_POST
def admissions_add(request):
    adm = normalize_adm(request.POST.get("admission_number", ""))
    if "/" not in adm:
        messages.error(request, "Enter an admission number like CPE/3671/25.")
    else:
        rec, created = AdmissionRecord.objects.get_or_create(admission_number=adm, defaults={
            "full_name": request.POST.get("full_name", "").strip()[:150], "course": request.POST.get("course", "").strip()[:120]})
        messages.success(request, f"{adm} added." if created else f"{adm} already exists.")
    return redirect("panel_admissions")


@staff_required
@require_POST
def admissions_delete(request, pk):
    rec = get_object_or_404(AdmissionRecord, pk=pk)
    if rec.registered or rec.is_admin:
        messages.error(request, "Can't delete a record that's registered or the admin record.")
    else:
        rec.delete()
        messages.success(request, f"{rec.admission_number} deleted.")
    return redirect(request.POST.get("next") or "panel_admissions")


@staff_required
@require_POST
def admissions_remove_samples(request):
    path = Path(settings.BASE_DIR) / "data" / "sample_admissions.csv"
    adms = set()
    if path.exists():
        with open(path, newline="", encoding="utf-8-sig") as fh:
            adms = {normalize_adm(r["admission_number"]) for r in csv.DictReader(fh)}
    n, _ = AdmissionRecord.objects.filter(admission_number__in=adms, registered=False, is_admin=False).delete()
    messages.success(request, f"Removed {n} unregistered sample admission numbers.")
    return redirect("panel_admissions")


@staff_required
def admissions_template(request):
    r = HttpResponse("admission_number,full_name,course\r\n", content_type="text/csv")
    r["Content-Disposition"] = 'attachment; filename="admissions_template.csv"'
    return r


# ---------------- users ----------------
@staff_required
def users(request):
    q = request.GET.get("q", "").strip()
    st = request.GET.get("s", "")
    qs = User.objects.all().select_related("profile").annotate(nreports=Count("reports_against", distinct=True))
    qs = qs.filter(username__startswith="DEMO/") if st == "demo" else qs.exclude(username__startswith="DEMO/")
    if q:
        qs = qs.filter(Q(username__icontains=normalize_adm(q)) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                       | Q(course__icontains=q) | Q(profile__full_name__icontains=q))
    if st == "banned":
        qs = qs.filter(is_active=False)
    elif st == "active":
        qs = qs.filter(is_active=True)
    elif st == "verified":
        qs = qs.filter(is_verified=True)
    elif st == "staff":
        qs = qs.filter(is_staff=True)
    elif st == "reported":
        qs = qs.filter(nreports__gt=0)
    page = Paginator(qs.order_by("-date_joined"), 25).get_page(request.GET.get("page"))
    keep = request.GET.copy()
    keep.pop("page", None)
    return render(request, "panel/users.html", {"page": page, "q": q, "s": st, "keep": keep.urlencode()})


@staff_required
def user_detail(request, user_id):
    u = get_object_or_404(User, pk=user_id)
    p = get_profile(u)
    return render(request, "panel/user_detail.html", {
        "u": u, "p": p, "photos": p.photos.all(),
        "against": u.reports_against.select_related("reporter"), "made": u.reports_made.select_related("reported"),
        "blocked_by": Block.objects.filter(blocked=u).count(), "matches": Match.objects.filter(Q(user_a=u) | Q(user_b=u)).count()})


def _ban(u, admin, reason):
    u.is_active = False
    u.ban_reason = reason[:200]
    u.save()
    Report.objects.filter(reported=u, status="open").update(status="resolved", handled_by=admin, handled_at=timezone.now(), admin_note="User banned")
    try:
        chat.push(u.id, {"type": "banned"})
    except Exception:
        pass


@staff_required
@require_POST
def user_action(request, user_id):
    u = get_object_or_404(User, pk=user_id)
    act = request.POST.get("action")
    back = request.POST.get("next") or "panel_users"
    if act in ("ban", "remove_staff") and u == request.user:
        messages.error(request, "You can't do that to your own account.")
    elif act == "ban" and u.is_superuser:
        messages.error(request, "The owner admin can't be banned.")
    elif act == "ban":
        _ban(u, request.user, request.POST.get("reason", "").strip() or "Violated community guidelines")
        messages.success(request, f"{u.username} banned.")
    elif act == "unban":
        u.is_active, u.ban_reason = True, ""
        u.save()
        messages.success(request, f"{u.username} restored.")
    elif act in ("verify", "unverify"):
        u.is_verified = act == "verify"
        u.save()
        messages.success(request, f"{u.username} {'verified ✔' if u.is_verified else 'verification removed'}.")
    elif act in ("make_staff", "remove_staff") and request.user.is_superuser:
        u.is_staff = act == "make_staff"
        u.save()
        messages.success(request, f"{u.username} is {'now an admin' if u.is_staff else 'no longer an admin'}.")
    else:
        messages.error(request, "Not allowed.")
    return redirect(back)


# ---------------- reports ----------------
@staff_required
def reports(request):
    st = request.GET.get("s", "open")
    qs = Report.objects.select_related("reporter", "reported", "handled_by")
    if st in ("open", "resolved", "dismissed"):
        qs = qs.filter(status=st)
    else:
        st = "all"
    items = list(qs[:100])
    counts = {r["reported"]: r["n"] for r in Report.objects.filter(status="open").values("reported").annotate(n=Count("id"))}
    for r in items:
        r.open_against = counts.get(r.reported_id, 0)
    return render(request, "panel/reports.html", {"items": items, "s": st})


@staff_required
@require_POST
def report_action(request, pk):
    r = get_object_or_404(Report, pk=pk)
    act = request.POST.get("action")
    note = request.POST.get("note", "").strip()[:300]
    if act == "ban":
        if r.reported.is_superuser or r.reported == request.user:
            messages.error(request, "This account can't be banned.")
            return redirect("panel_reports")
        _ban(r.reported, request.user, note or r.get_reason_display())
        messages.success(request, f"{r.reported.username} banned and their open reports resolved.")
        return redirect("panel_reports")
    if act in ("resolve", "dismiss"):
        r.status = "resolved" if act == "resolve" else "dismissed"
        r.handled_by, r.handled_at, r.admin_note = request.user, timezone.now(), note
        r.save()
        messages.success(request, "Report updated.")
    return redirect("panel_reports")
