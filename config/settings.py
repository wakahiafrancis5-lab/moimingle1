"""
MoiMingle settings.
Locally (no .env needed): SQLite + local photo folder + DEBUG on.
On Railway: everything comes from environment variables (see DEPLOY.txt).
"""
import os
import warnings
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env(name, default=""):
    return os.environ.get(name, default).strip()


def flag(name, default="0"):
    return env(name, default).lower() in ("1", "true", "yes", "on")


DEBUG = flag("DEBUG", "1")  # production sets DEBUG=0

SECRET_KEY = env("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-change-me-before-deploying"
    else:
        raise ImproperlyConfigured("Set the DJANGO_SECRET_KEY environment variable.")

# ---- hosts / CSRF
if DEBUG:
    ALLOWED_HOSTS = ["*"]
    CSRF_TRUSTED_ORIGINS = []
else:
    _hosts = [h.strip() for h in env("ALLOWED_HOSTS").split(",") if h.strip()]
    if env("RAILWAY_PUBLIC_DOMAIN"):
        _hosts.append(env("RAILWAY_PUBLIC_DOMAIN"))
    CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in _hosts]
    ALLOWED_HOSTS = _hosts + ["healthcheck.railway.app"]

INSTALLED_APPS = [
    "daphne",  # must be first: makes runserver use ASGI (WebSockets)
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "channels",
    "accounts",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "accounts.middleware.ProfileBasicsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "accounts.context.profile_context",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---- real-time layer: Redis if REDIS_URL is set, otherwise in-memory (fine for 1 server process)
if env("REDIS_URL"):
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels_redis.core.RedisChannelLayer",
                                  "CONFIG": {"hosts": [env("REDIS_URL")]}}}
else:
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# ---- database: Supabase Postgres if DATABASE_URL is set, otherwise local SQLite
if env("DATABASE_URL"):
    DATABASES = {"default": dj_database_url.parse(
        env("DATABASE_URL"),
        conn_max_age=int(env("DB_CONN_MAX_AGE", "0")),  # 0 = friendly to Supabase's pooler limits
        ssl_require=flag("DB_SSL", "1"))}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3",
                             "OPTIONS": {"timeout": 20}}}

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [{"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 6}}]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True

# ---- static + media
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

# Profile photos -> Supabase Storage (public bucket) through its S3-compatible API
SUPABASE_PROJECT_REF = env("SUPABASE_PROJECT_REF")
SUPABASE_BUCKET = env("SUPABASE_BUCKET", "photos")
if SUPABASE_PROJECT_REF and env("SUPABASE_S3_ACCESS_KEY") and env("SUPABASE_S3_SECRET_KEY"):
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": SUPABASE_BUCKET,
            "access_key": env("SUPABASE_S3_ACCESS_KEY"),
            "secret_key": env("SUPABASE_S3_SECRET_KEY"),
            "endpoint_url": env("SUPABASE_S3_ENDPOINT") or f"https://{SUPABASE_PROJECT_REF}.storage.supabase.co/storage/v1/s3",
            "region_name": env("SUPABASE_REGION", "us-east-1"),
            "addressing_style": "path",
            "signature_version": "s3v4",
            "custom_domain": f"{SUPABASE_PROJECT_REF}.supabase.co/storage/v1/object/public/{SUPABASE_BUCKET}",
            "url_protocol": "https:",
            "querystring_auth": False,
            "file_overwrite": False,
        },
    }
elif not DEBUG:
    warnings.warn("Supabase Storage is not configured: uploaded photos will be lost on every redeploy!")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "landing"

# ---- production hardening (Railway terminates HTTPS in front of us)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

LOGGING = {  # make errors show up in Railway's log viewer
    "version": 1, "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {"django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False}},
}
