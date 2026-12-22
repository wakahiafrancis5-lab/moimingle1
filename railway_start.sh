#!/bin/bash
set -e
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py enable_rls || true
python manage.py bootstrap
exec daphne -b 0.0.0.0 -p "${PORT:-8000}" config.asgi:application
