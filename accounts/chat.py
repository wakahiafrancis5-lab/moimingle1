import random
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone
from .models import Message, User, Profile, get_profile
from . import social

MAX_LEN = 1000
DEMO_REPLIES = ["Hey! 😊 Nice to hear from you", "Haha you made me smile 😄", "Tell me more about yourself!",
                "I was just thinking about getting coffee at the library ☕", "That sounds fun! What are you studying again?",
                "Ooh I like that 💕", "We should meet up on campus sometime 🌅", "Same here! Moi life is hectic but good"]


def push(user_id, payload):
    """Send a live event to all open tabs of a user (usable from normal sync code)."""
    async_to_sync(get_channel_layer().group_send)(f"user_{user_id}", {"type": "live.event", "payload": payload})


def unread_total(user):
    return Message.objects.filter(match__in=social.matches_qs(user), read_at__isnull=True).exclude(sender=user).count()


def serialize(m):
    t = timezone.localtime(m.created_at)
    return {"id": m.id, "from": m.sender_id, "body": m.body, "time": t.strftime("%H:%M"),
            "day": t.date().isoformat(), "read": m.read_at is not None}


def partner_ids(user):
    return {(m.user_b_id if m.user_a_id == user.id else m.user_a_id) for m in social.matches_qs(user)}


def create_message(me, other_id, body):
    body = (body or "").strip()[:MAX_LEN]
    try:
        other_id = int(other_id)
    except (TypeError, ValueError):
        return None
    if not body:
        return None
    other = User.objects.filter(pk=other_id, is_active=True).first()
    if not other or other.id == me.id:
        return None
    match = social.get_match(me, other)
    if not match:
        return None
    m = Message.objects.create(match=match, sender=me, body=body)
    return {"msg": {**serialize(m), "to": other.id}, "from_name": get_profile(me).first_name,
            "to_unread": unread_total(other), "to_demo": other.username.startswith("DEMO/")}


def mark_read(me, other_id):
    other = User.objects.filter(pk=other_id).first()
    match = social.get_match(me, other) if other else None
    if not match:
        return 0
    return Message.objects.filter(match=match, sender=other, read_at__isnull=True).update(read_at=timezone.now())


def history(me, other_id, before=None, limit=40):
    other = User.objects.filter(pk=other_id).first()
    match = social.get_match(me, other) if other else None
    if not match:
        return [], False
    qs = Message.objects.filter(match=match)
    if before:
        qs = qs.filter(id__lt=before)
    rows = list(qs.order_by("-id")[:limit + 1])
    more = len(rows) > limit
    return list(reversed(rows[:limit])), more


def touch(user):
    Profile.objects.filter(user=user).update(last_seen=timezone.now())


def create_demo_reply(demo_id, to_id):
    demo = User.objects.filter(pk=demo_id).first()
    return create_message(demo, to_id, random.choice(DEMO_REPLIES)) if demo else None


def last_seen_text(profile):
    if not profile.last_seen:
        return "Offline"
    from django.utils.timesince import timesince
    return "Last seen " + (timesince(profile.last_seen) + " ago" if (timezone.now() - profile.last_seen).total_seconds() > 60 else "just now")


def notif_unread(user):
    from .models import Notification
    return Notification.objects.filter(user=user, is_read=False).count()


def notif_mark_read(user):
    from .models import Notification
    return Notification.objects.filter(user=user, is_read=False).update(is_read=True)
