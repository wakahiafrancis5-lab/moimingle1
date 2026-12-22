from django import forms
from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import User, Block, Report, AdmissionRecord, ProfilePhoto, get_profile, notify
from . import social


class ReportForm(forms.Form):
    reason = forms.ChoiceField(choices=Report.REASONS, widget=forms.RadioSelect, label="What's the problem?")
    details = forms.CharField(required=False, max_length=500, label="Tell us more (optional)",
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "What happened?", "maxlength": 500}))
    block = forms.BooleanField(required=False, initial=True, label="Also block this person so we never see each other")


def guidelines(request):
    return render(request, "safety/guidelines.html")


@login_required
def report(request, user_id):
    other = get_object_or_404(User, pk=user_id, is_active=True)
    if other == request.user:
        return redirect("profile")
    form = ReportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cd = form.cleaned_data
        rep, created = Report.objects.get_or_create(reporter=request.user, reported=other, status="open",
                                                    defaults={"reason": cd["reason"], "details": cd["details"]})
        if not created:
            rep.reason, rep.details = cd["reason"], cd["details"]
            rep.save()
        else:
            who = get_profile(request.user).first_name
            for staff in User.objects.filter(is_staff=True, is_active=True):
                notify(staff, None, "system", f"🚩 New report: {who} reported {get_profile(other).first_name}", "/panel/reports/")
        if cd["block"]:
            social.block_user(request.user, other)
        messages.success(request, "Thanks — our admins will review your report." + (" They've been blocked." if cd["block"] else ""))
        return redirect("discover")
    return render(request, "safety/report.html", {"form": form, "p": get_profile(other), "o": other})


@login_required
@require_POST
def block(request, user_id):
    other = get_object_or_404(User, pk=user_id)
    if other != request.user:
        social.block_user(request.user, other)
        messages.success(request, f"{get_profile(other).first_name} is blocked. You won't see each other.")
    return redirect("discover")


@login_required
@require_POST
def unblock(request, user_id):
    Block.objects.filter(blocker=request.user, blocked_id=user_id).delete()
    messages.success(request, "Unblocked.")
    return redirect("account")


@login_required
def account(request):
    pw = PasswordChangeForm(request.user, request.POST or None) if request.POST.get("do") == "password" else PasswordChangeForm(request.user)
    if request.method == "POST" and request.POST.get("do") == "password" and pw.is_valid():
        user = pw.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Password changed 🔒")
        return redirect("account")
    blocked = [get_profile(b.blocked) for b in Block.objects.filter(blocker=request.user).select_related("blocked")]
    return render(request, "safety/account.html", {"pw": pw, "blocked": blocked})


@login_required
@require_POST
def delete_account(request):
    u = request.user
    if u.is_superuser:
        messages.error(request, "The owner admin account can't be deleted here.")
        return redirect("account")
    if not u.check_password(request.POST.get("password", "")):
        messages.error(request, "Wrong password — account not deleted.")
        return redirect("account")
    for ph in ProfilePhoto.objects.filter(profile__user=u):
        ph.image.delete(save=False)
    AdmissionRecord.objects.filter(admission_number=u.username).update(registered=False)
    logout(request)
    u.delete()
    messages.success(request, "Your account has been deleted. Take care 💗")
    return redirect("landing")
