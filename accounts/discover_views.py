import random
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from .models import User, Profile, ProfileView, Notification, Swipe, get_profile, notify
from . import social


def _cover(p):
    photos = list(p.photos.all())
    return photos[0].image.url if photos else ""


def _common(me, p):
    mine = set(me.interest_list)
    return [i for i in p.interest_list if i in mine]


GENDER_OPTS = [("everyone", "Everyone"), ("female", "Women"), ("male", "Men")]
SORTS = [("random", "Surprise me"), ("new", "Newest members"), ("common", "Most in common")]


def _int(v, lo, hi):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return None


@login_required
def discover(request):
    me = get_profile(request.user)
    GET = request.GET
    g = GET.get("g") or me.interested_in or "everyone"
    if g not in ("male", "female", "everyone"):
        g = "everyone"
    f = {"g": g, "age_min": _int(GET.get("age_min"), 18, 60), "age_max": _int(GET.get("age_max"), 18, 60),
         "course": GET.get("course", "").strip(), "year": GET.get("year", ""), "looking": GET.get("looking", ""),
         "interest": GET.get("interest", ""), "photos": GET.get("photos") == "1",
         "sort": GET.get("sort") if GET.get("sort") in dict(SORTS) else "random"}
    qs = (Profile.objects.filter(user__is_active=True).exclude(user=request.user)
          .exclude(full_name="").exclude(gender="").exclude(age__isnull=True))
    qs = qs.exclude(user_id__in=Swipe.objects.filter(from_user=request.user).values("to_user_id"))
    qs = qs.exclude(user_id__in=social.blocked_ids(request.user))
    if g != "everyone":
        qs = qs.filter(gender=g)
    if f["age_min"]:
        qs = qs.filter(age__gte=f["age_min"])
    if f["age_max"]:
        qs = qs.filter(age__lte=f["age_max"])
    if f["course"]:
        qs = qs.filter(user__course__iexact=f["course"])
    if f["year"] in dict(Profile.YEAR):
        qs = qs.filter(year_of_study=f["year"])
    if f["looking"] in dict(Profile.LOOKING):
        qs = qs.filter(looking_for=f["looking"])
    if f["interest"] in Profile.INTERESTS:
        qs = qs.filter(interests__icontains=f["interest"])
    if f["photos"]:
        qs = qs.filter(photos__isnull=False).distinct()
    if f["sort"] == "new":
        qs = qs.order_by("-created_at")
    cards = list(qs.select_related("user").prefetch_related("photos")[:120])
    if f["interest"] in Profile.INTERESTS:
        cards = [p for p in cards if f["interest"] in p.interest_list]
    for p in cards:
        p.cover = _cover(p)
        p.common = _common(me, p)
    if f["sort"] == "random":
        random.shuffle(cards)
        cards.sort(key=lambda p: not p.cover)  # people with photos first (stable)
    elif f["sort"] == "common":
        cards.sort(key=lambda p: -len(p.common))

    # active-filter chips, each with a link that removes just that filter
    def without(*keys):
        q = GET.copy()
        for k in keys:
            q.pop(k, None)
        return "?" + q.urlencode()
    active = []
    if f["age_min"] or f["age_max"]:
        active.append((f"Age {f['age_min'] or 18}–{f['age_max'] or 60}", without("age_min", "age_max")))
    if f["course"]:
        active.append((f["course"], without("course")))
    if f["year"] in dict(Profile.YEAR):
        active.append((dict(Profile.YEAR)[f["year"]], without("year")))
    if f["looking"] in dict(Profile.LOOKING):
        active.append((dict(Profile.LOOKING)[f["looking"]], without("looking")))
    if f["interest"] in Profile.INTERESTS:
        active.append((f["interest"], without("interest")))
    if f["photos"]:
        active.append(("With photos", without("photos")))
    courses = sorted({c for c in User.objects.exclude(course="").values_list("course", flat=True)})
    return render(request, "discover/discover.html", {
        "cards": cards[:40], "g": g, "f": f, "active": active, "courses": courses,
        "gopts": GENDER_OPTS, "sorts": SORTS, "years": Profile.YEAR, "lookings": Profile.LOOKING,
        "interests": Profile.INTERESTS, "supers_left": social.supers_left(request.user)})


@login_required
def user_profile(request, user_id):
    if user_id == request.user.id:
        return redirect("profile")
    p = get_object_or_404(Profile.objects.select_related("user"), user_id=user_id, user__is_active=True)
    if not p.basics_complete or user_id in social.blocked_ids(request.user):
        raise Http404
    me = get_profile(request.user)
    # record the view + notify (max one notification per viewer per 30 min)
    pv, created = ProfileView.objects.get_or_create(viewer=request.user, viewed=p.user)
    if not created:
        pv.count += 1
        pv.save()
    recent = timezone.now() - timedelta(minutes=30)
    if not Notification.objects.filter(user=p.user, actor=request.user, kind="view", created_at__gte=recent).exists():
        notify(p.user, request.user, "view", f"{me.first_name} viewed your profile",
               reverse("user_profile", args=[request.user.id]))
    common = _common(me, p)
    score = 40 + 10 * len(common) + (15 if p.looking_for and p.looking_for == me.looking_for else 0) \
        + (10 if p.user.course and p.user.course.lower() == (request.user.course or "").lower() else 0)
    return render(request, "discover/user_profile.html", {
        "p": p, "photos": list(p.photos.all()), "common": common, "score": min(score, 99),
        "st": social.state(request.user, p.user), "supers_left": social.supers_left(request.user)})


@login_required
def visitors(request):
    views = list(ProfileView.objects.filter(viewed=request.user).exclude(viewer_id__in=social.blocked_ids(request.user))
                 .select_related("viewer__profile").prefetch_related("viewer__profile__photos")[:60])
    for v in views:
        v.p = v.viewer.profile
        v.cover = _cover(v.p)
    return render(request, "discover/visitors.html", {"views": views})


@login_required
def notifications(request):
    k = request.GET.get("k", "all")
    qs = Notification.objects.filter(user=request.user)
    if k == "likes":
        qs = qs.filter(kind__in=("like", "match"))
    elif k == "views":
        qs = qs.filter(kind="view")
    else:
        k = "all"
    items = list(qs.select_related("actor__profile").prefetch_related("actor__profile__photos")[:80])
    today = timezone.localdate()
    for n in items:
        p = getattr(n.actor, "profile", None) if n.actor else None
        n.cover = _cover(p) if p else ""
        n.initial = p.initial if p else "♥"
        n.group = "Today" if timezone.localtime(n.created_at).date() == today else "Earlier"
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    from . import chat
    chat.push(request.user.id, {"type": "notif_unread", "count": 0})
    return render(request, "discover/notifications.html", {"items": items, "k": k})


@login_required
def notifications_clear(request):
    if request.method == "POST":
        Notification.objects.filter(user=request.user).delete()
    return redirect("notifications")
