from .models import get_profile, Notification, Report
from . import social, chat


def profile_context(request):
    u = getattr(request, "user", None)
    if not u or not u.is_authenticated or request.path.startswith("/admin/"):
        return {}
    p = get_profile(u)
    todo = p.todo() if p.basics_complete else []
    return {"open_reports": Report.objects.filter(status="open").count() if u.is_staff else 0, "unread_msgs": chat.unread_total(u), "likes_pending": social.pending_likes_qs(u).count(), "matches_count": social.matches_qs(u).count(), "unread_count": Notification.objects.filter(user=u, is_read=False).count(), "my_profile": p, "completeness": p.completeness if p.basics_complete else 0,
            "todo_list": todo, "next_todo": todo[0] if todo else None}
