import csv
from django.core.management.base import BaseCommand
from accounts.models import AdmissionRecord, normalize_adm


class Command(BaseCommand):
    help = "Import admission numbers from a CSV (columns: admission_number,full_name,course)"

    def add_arguments(self, parser):
        parser.add_argument("csv_path")

    def handle(self, *args, **opts):
        new = upd = 0
        with open(opts["csv_path"], newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                adm = normalize_adm(row.get("admission_number", ""))
                if not adm:
                    continue
                _, created = AdmissionRecord.objects.update_or_create(
                    admission_number=adm,
                    defaults={"full_name": (row.get("full_name") or "").strip(),
                              "course": (row.get("course") or "").strip()})
                new += created
                upd += not created
        self.stdout.write(self.style.SUCCESS(f"Imported: {new} new, {upd} updated"))
