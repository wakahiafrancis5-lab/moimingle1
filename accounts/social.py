from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from .models import Swipe, Match, Block, get_profile, notify

LIKES = ("like", "super")
SUPER_DAILY = 3


def supers_left(user):
    today = timezone.localdate()
    used = Swipe.objects.filter(from_user=user, kind="super", updated_at__date=today).count()
    return max(SUPER_DAILY - used, 0)


def get_match(a, b):
    lo, hi = (a, b) if a.id < b.id else (b, a)
    return Match.objects.filter(user_a=lo, user_b=hi).first()


def matches_qs(user):
    return Match.objects.filter(Q(user_a=user) | Q(user_b=user), user_a__is_active=True, user_b__is_active=True)


def pending_likes_qs(user):
    """Likes/super-likes I received and haven't answered yet."""
    answered = Swipe.objects.filter(from_user=user).values("to_user_id")
    return (Swipe.objects.filter(to_user=user, kind__in=LIKES, from_user__is_active=True)
            .exclude(from_user_id__in=answered).exclude(from_user_id__in=blocked_ids(user)))


def state(me, other):
    mine = Swipe.objects.filter(from_user=me, to_user=other).first()
    theirs = Swipe.objects.filter(from_user=other, to_user=me, kind__in=LIKES).first()
    return {"my": mine.kind if mine else "", "they_liked": bool(theirs),
            "they_super": bool(theirs and theirs.kind == "super"), "matched": bool(get_match(me, other))}


def _photo(profile):
    ph = profile.primary_photo
    return ph.image.url if ph else ""


def do_react(me, target, kind):
    if get_match(me, target):
        return {"status": "ok", "kind": kind, "supers_left": supers_left(me)}
    sw = Swipe.objects.filter(from_user=me, to_user=target).first()
    prev = sw.kind if sw else ""
    if kind == "super" and prev != "super" and supers_left(me) <= 0:
        return {"status": "limit", "supers_left": 0}
    if sw is None:
        sw = Swipe.objects.create(from_user=me, to_user=target, kind=kind)
    else:
        if prev in LIKES and kind == "pass":
            return {"status": "ok", "kind": prev, "supers_left": supers_left(me)}
        if prev == "super" and kind == "like":
            return {"status": "ok", "kind": prev, "supers_left": supers_left(me)}
        if prev != kind:
            sw.kind = kind
            sw.save()
    out = {"status": "ok", "kind": kind, "supers_left": supers_left(me)}
    if kind in LIKES:
        mp, tp = get_profile(me), get_profile(target)
        reverse_like = Swipe.objects.filter(from_user=target, to_user=me, kind__in=LIKES).exists()
        if reverse_like:
            lo, hi = (me, target) if me.id < target.id else (target, me)
            m, new = Match.objects.get_or_create(user_a=lo, user_b=hi)
            if new:
                notify(target, me, "match", f"It's a match with {mp.first_name}! 🎉", reverse("matches"))
                notify(me, target, "match", f"It's a match with {tp.first_name}! 🎉", reverse("matches"))
            out.update(status="match", match={
                "name": tp.first_name, "photo": _photo(tp), "initial": tp.initial,
                "me_photo": _photo(mp), "me_initial": mp.initial, "url": reverse("chat", args=[target.id])})
        elif prev != kind:
            if kind == "super":
                notify(target, me, "like", f"{mp.first_name} super-liked you ⭐", reverse("likes"))
            else:
                notify(target, me, "like", f"{mp.first_name} liked you 💘", reverse("likes"))
    return out


def blocked_ids(user):
    """Everyone I blocked + everyone who blocked me (invisible to each other)."""
    mine = set(Block.objects.filter(blocker=user).values_list("blocked_id", flat=True))
    theirs = set(Block.objects.filter(blocked=user).values_list("blocker_id", flat=True))
    return mine | theirs


def block_user(me, other):
    Block.objects.get_or_create(blocker=me, blocked=other)
    m = get_match(me, other)
    if m:
        m.delete()  # also removes the chat
    Swipe.objects.filter(Q(from_user=me, to_user=other) | Q(from_user=other, to_user=me)).delete()
