from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .forms import AdmissionCheckForm, SetPasswordForm, LoginForm
from .models import AdmissionRecord, User, get_profile


def landing(request):
    if request.user.is_authenticated:
        return redirect("home")
    return render(request, "landing.html")


def register(request):
    """Step 1: verify admission number + course."""
    if request.user.is_authenticated:
        return redirect("home")
    form = AdmissionCheckForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        request.session["verified_adm"] = form.cleaned_data["admission_number"]
        request.session["verified_course"] = form.cleaned_data["course"].strip()
        return redirect("confirmed")
    return render(request, "register.html", {"form": form})


def confirmed(request):
    """Step 2: 'we confirmed you are a student' screen."""
    adm = request.session.get("verified_adm")
    if not adm:
        return redirect("register")
    rec = AdmissionRecord.objects.filter(admission_number=adm).first()
    return render(request, "confirmed.html", {"adm": adm, "rec": rec})


def set_password(request):
    """Step 3: set password, create account, log in."""
    adm = request.session.get("verified_adm")
    if not adm:
        return redirect("register")
    rec = AdmissionRecord.objects.filter(admission_number=adm, registered=False).first()
    if not rec:
        request.session.flush()
        return redirect("register")
    form = SetPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.create_user(
            username=adm, password=form.cleaned_data["password1"],
            first_name=(rec.full_name or "").split(" ")[0],
            course=request.session.get("verified_course") or rec.course,
        )
        if rec.is_admin:
            user.is_staff = user.is_superuser = True
            user.save()
        rec.registered = True
        rec.save()
        request.session.pop("verified_adm", None)
        request.session.pop("verified_course", None)
        login(request, user)
        messages.success(request, "Account created. Welcome to MoiMingle! 💖")
        return redirect("profile_setup")
    return render(request, "set_password.html", {"form": form, "adm": adm})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        p = get_profile(form.user)
        if p.basics_complete and p.completeness < 100:
            messages.info(request, f"Your profile is {p.completeness}% complete — finish it to get more matches 💘")
        return redirect(request.GET.get("next") or "home")
    return render(request, "login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("landing")


@login_required
def home(request):
    return render(request, "home.html")
