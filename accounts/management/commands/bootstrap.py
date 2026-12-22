import os
from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from accounts.models import AdmissionRecord, User

ADMIN_ADM = "CPE/3671/25"


class Command(BaseCommand):
    help = "Create the admin admission record (and, locally, the sample admission numbers)"

    def handle(self, *args, **opts):
        rec, _ = AdmissionRecord.objects.update_or_create(
            admission_number=ADMIN_ADM, defaults={"is_admin": True, "full_name": "Admin"})
        sample = Path(settings.BASE_DIR) / "data" / "sample_admissions.csv"
        if settings.DEBUG and sample.exists():  # never load test numbers on the live site
            call_command("import_admissions", str(sample))
        pw = os.environ.get("ADMIN_PASSWORD", "").strip()
        if pw and not User.objects.filter(username=ADMIN_ADM).exists():
            u = User.objects.create_user(username=ADMIN_ADM, password=pw, first_name="Admin",
                                         is_staff=True, is_superuser=True)
            rec.registered = True
            rec.save()
            self.stdout.write(self.style.SUCCESS(f"Admin account {u.username} created from ADMIN_PASSWORD."))
            return
        self.stdout.write(self.style.SUCCESS(f"Admin admission {ADMIN_ADM} ready."))
