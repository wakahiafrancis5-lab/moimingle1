from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import User, Swipe, Match, get_profile
from . import social


def _cover(p):
    photos = list(p.photos.all())
    return photos[0].image.url if photos else ""


@login_required
@require_POST
def react(request, user_id):
    kind = request.POST.get("kind")
    if kind not in ("like", "super", "pass"):
        return JsonResponse({"status": "error"}, status=400)
    target = get_object_or_404(User, pk=user_id, is_active=True)
    if target == request.user or not get_profile(target).basics_complete or target.id in social.blocked_ids(request.user):
        raise Http404
    return JsonResponse(social.do_react(request.user, target, kind))


@login_required
def likes(request):
    me = request.user
    tab = request.GET.get("tab", "received")
    if tab == "sent":
        sw = list(Swipe.objects.filter(from_user=me, kind__in=social.LIKES, to_user__is_active=True)
                  .select_related("to_user__profile").prefetch_related("to_user__profile__photos")[:60])
        matched = {(m.user_b_id if m.user_a_id == me.id else m.user_a_id) for m in social.matches_qs(me)}
        items = []
        for s in sw:
            p = s.to_user.profile
            p.cover = _cover(p); p.sw = s; p.matched = s.to_user_id in matched
            items.append(p)
    else:
        tab = "received"
        sw = list(social.pending_likes_qs(me).select_related("from_user__profile")
                  .prefetch_related("from_user__profile__photos").order_by("-kind", "-created_at")[:60])  # 'super' sorts after 'like' alphabetically -> desc puts super first
        items = []
        for s in sw:
            p = s.from_user.profile
            p.cover = _cover(p); p.sw = s
            items.append(p)
    return render(request, "social/likes.html", {"items": items, "tab": tab, "supers_left": social.supers_left(me)})


@login_required
def matches(request):
    me = request.user
    ms = list(social.matches_qs(me).select_related("user_a__profile", "user_b__profile")
              .prefetch_related("user_a__profile__photos", "user_b__profile__photos"))
    for m in ms:
        m.o = m.other(me)
        m.p = m.o.profile
        m.cover = _cover(m.p)
    return render(request, "social/matches.html", {"matches": ms})


@login_required
@require_POST
def unmatch(request, user_id):
    other = get_object_or_404(User, pk=user_id)
    m = social.get_match(request.user, other)
    if m:
        m.delete()
        Swipe.objects.filter(from_user=request.user, to_user=other).update(kind="pass")
        messages.success(request, "Unmatched.")
    return redirect("matches")
