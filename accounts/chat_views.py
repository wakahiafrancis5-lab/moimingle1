from django.contrib import messages as dj_messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
import json
from .models import User, Message, get_profile
from . import chat, presence, social


def _other(request, user_id):
    other = get_object_or_404(User, pk=user_id, is_active=True)
    match = social.get_match(request.user, other)
    return other, match


@login_required
def inbox(request):
    me = request.user
    convs, fresh = [], []
    for m in social.matches_qs(me).select_related("user_a__profile", "user_b__profile"):
        o = m.other(me)
        p = o.profile
        last = Message.objects.filter(match=m).order_by("-id").first()
        item = {"o": o, "p": p, "m": m, "last": last, "online": presence.is_online(o.id)}
        if last:
            item["unread"] = Message.objects.filter(match=m, sender=o, read_at__isnull=True).count()
            item["mine"] = last.sender_id == me.id
            convs.append(item)
        else:
            fresh.append(item)
    convs.sort(key=lambda c: c["last"].id, reverse=True)
    return render(request, "chat/inbox.html", {"convs": convs, "fresh": fresh})


@login_required
def chat_view(request, user_id):
    other, match = _other(request, user_id)
    if not match:
        dj_messages.info(request, "You can chat once you've matched 💞")
        return redirect("user_profile", user_id=other.id)
    if chat.mark_read(request.user, other.id):
        chat.push(other.id, {"type": "read", "by": request.user.id})
    rows, more = chat.history(request.user, other.id, limit=50)
    p = get_profile(other)
    online = presence.is_online(other.id)
    return render(request, "chat/chat.html", {
        "o": other, "p": p, "msgs": rows, "more": more, "online": online,
        "last_seen": "" if online else chat.last_seen_text(p), "today": timezone.localdate()})


@login_required
def chat_history(request, user_id):
    other, match = _other(request, user_id)
    if not match:
        raise Http404
    try:
        before = int(request.GET.get("before", 0))
    except ValueError:
        before = 0
    rows, more = chat.history(request.user, other.id, before=before)
    return JsonResponse({"messages": [chat.serialize(m) for m in rows], "more": more})


@login_required
@require_POST
def chat_send(request, user_id):
    """HTTP fallback used only when the WebSocket is not connected."""
    try:
        body = json.loads(request.body or b"{}").get("body", "")
    except ValueError:
        body = request.POST.get("body", "")
    res = chat.create_message(request.user, user_id, body)
    if not res:
        return JsonResponse({"ok": False}, status=400)
    msg = res["msg"]
    chat.push(msg["to"], {"type": "message", **msg, "name": res["from_name"], "unread": res["to_unread"]})
    chat.push(request.user.id, {"type": "message", **msg})
    return JsonResponse({"ok": True, "msg": msg})
