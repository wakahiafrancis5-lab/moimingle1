from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Supabase safety: turn on Row Level Security for every table so the public Data API can't read them. (Django connects as the table owner and is unaffected.)"

    def handle(self, *args, **opts):
        if connection.vendor != "postgresql":
            self.stdout.write("Not using Postgres - nothing to do.")
            return
        with connection.cursor() as c:
            c.execute("""DO $$ DECLARE r record; BEGIN
                FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP
                    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', r.tablename);
                END LOOP; END $$;""")
        self.stdout.write(self.style.SUCCESS("Row Level Security enabled on all tables."))
