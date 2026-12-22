import uuid
from io import BytesIO
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from PIL import Image, ImageOps
from .models import get_profile, ProfilePhoto
from .profile_forms import ProfileForm, BASICS, ABOUT

MAX_BYTES = 10 * 1024 * 1024


@login_required
def setup_basics(request):
    p = get_profile(request.user)
    form = ProfileForm(request.POST or None, instance=p, user=request.user, only=BASICS)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("profile_setup_about")
    return render(request, "profile/setup_basics.html", {"form": form, "step": 1})


@login_required
def setup_about(request):
    p = get_profile(request.user)
    form = ProfileForm(request.POST or None, instance=p, user=request.user, only=ABOUT)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("profile_setup_photos")
    return render(request, "profile/setup_about.html", {"form": form, "step": 2})


@login_required
def setup_photos(request):
    p = get_profile(request.user)
    return render(request, "profile/setup_photos.html", {"step": 3, "photos": p.photos.all(), "max": ProfilePhoto.MAX, "wizard": True})


@login_required
def profile_view(request):
    p = get_profile(request.user)
    return render(request, "profile/profile.html", {"p": p, "photos": p.photos.all()})


@login_required
def profile_edit(request):
    p = get_profile(request.user)
    form = ProfileForm(request.POST or None, instance=p, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated ✨")
        return redirect("profile")
    return render(request, "profile/edit.html", {"form": form})


@login_required
def profile_photos(request):
    p = get_profile(request.user)
    return render(request, "profile/photos.html", {"photos": p.photos.all(), "max": ProfilePhoto.MAX})


def _process(f):
    img = Image.open(f)
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((1080, 1440))
    buf = BytesIO()
    img.save(buf, "JPEG", quality=85, optimize=True)
    return ContentFile(buf.getvalue(), name=f"{uuid.uuid4().hex}.jpg")


def _back(request):
    return redirect("profile_setup_photos" if request.POST.get("wizard") else "profile_photos")


@login_required
@require_POST
def photo_upload(request):
    p = get_profile(request.user)
    added = 0
    for f in request.FILES.getlist("photos"):
        if p.photos.count() >= ProfilePhoto.MAX:
            messages.error(request, f"You can have up to {ProfilePhoto.MAX} photos.")
            break
        if f.size > MAX_BYTES:
            messages.error(request, f"{f.name} is too big (max 10 MB).")
            continue
        try:
            img = _process(f)
        except Exception:
            messages.error(request, f"{f.name} isn't a valid image.")
            continue
        ProfilePhoto.objects.create(profile=p, image=img, is_primary=not p.photos.exists())
        added += 1
    if added:
        messages.success(request, f"{added} photo{'s' if added > 1 else ''} added 📸")
    return _back(request)


@login_required
@require_POST
def photo_primary(request, pk):
    p = get_profile(request.user)
    ph = get_object_or_404(ProfilePhoto, pk=pk, profile=p)
    p.photos.update(is_primary=False)
    ph.is_primary = True
    ph.save()
    return _back(request)


@login_required
@require_POST
def photo_delete(request, pk):
    p = get_profile(request.user)
    ph = get_object_or_404(ProfilePhoto, pk=pk, profile=p)
    was_primary = ph.is_primary
    ph.image.delete(save=False)
    ph.delete()
    if was_primary:
        nxt = p.photos.first()
        if nxt:
            nxt.is_primary = True
            nxt.save()
    return _back(request)
