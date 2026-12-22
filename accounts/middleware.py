from django.shortcuts import redirect
from .models import get_profile


class ProfileBasicsMiddleware:
    """Logged-in users must finish name/gender/age before using the site."""
    EXEMPT = ("/profile/setup/", "/logout/", "/admin/", "/panel/", "/static/", "/media/", "/favicon")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        u = request.user
        if u.is_authenticated and not request.path.startswith(self.EXEMPT):
            if not get_profile(u).basics_complete:
                return redirect("profile_setup")
        return self.get_response(request)
