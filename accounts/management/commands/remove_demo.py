from django.core.management.base import BaseCommand
from accounts.models import User, ProfilePhoto


class Command(BaseCommand):
    help = "Delete all DEMO/ test users, their profiles and photos"

    def handle(self, *args, **opts):
        users = User.objects.filter(username__startswith="DEMO/")
        for ph in ProfilePhoto.objects.filter(profile__user__in=users):
            ph.image.delete(save=False)
        n = users.count()
        users.delete()
        self.stdout.write(self.style.SUCCESS(f"Removed {n} demo users."))
