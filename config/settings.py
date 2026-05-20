"""Django settings.

Reads its values from :mod:`config.app_settings` (a Pydantic-validated
view of the process environment).
"""
from __future__ import annotations

from pathlib import Path

import dj_database_url

from config.app_settings import get_settings

BASE_DIR = Path(__file__).resolve().parent.parent
_settings = get_settings()


SECRET_KEY = _settings.django_secret_key
DEBUG = _settings.django_debug
ALLOWED_HOSTS = _settings.allowed_hosts_list

INSTALLED_APPS = [
    "daphne",
    "django.contrib.staticfiles",
    "corsheaders",
    "strawberry_django",
    "apps.core",
    "apps.users",
    "apps.tenants",
    "apps.memberships",
    "apps.authn",
]

if _settings.enable_realtime:
    INSTALLED_APPS += ["channels", "apps.realtime"]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "apps.authn.middleware.JWTAuthenticationMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# ---- Database -------------------------------------------------------------
if _settings.database_url:
    DATABASES = {
        "default": dj_database_url.parse(
            _settings.database_url,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(BASE_DIR / "db.sqlite3"),
        }
    }


# ---- i18n / time ----------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# ---- Static ---------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---- CORS -----------------------------------------------------------------
CORS_ALLOWED_ORIGINS = _settings.cors_allowed_origins_list
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
    "x-tenant-slug",
]


# ---- Channels (realtime) --------------------------------------------------
if _settings.enable_realtime:
    if _settings.channel_layer_backend == "redis" and _settings.redis_url:
        CHANNEL_LAYERS = {
            "default": {
                "BACKEND": "channels_redis.core.RedisChannelLayer",
                "CONFIG": {"hosts": [_settings.redis_url]},
            }
        }
    else:
        CHANNEL_LAYERS = {
            "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}
        }


# ---- Auth model ------------------------------------------------------------
# We do NOT use Django's auth user system. Identity comes from the JWT, and
# password hashing for the local provider uses ``django.contrib.auth.hashers``
# directly (which doesn't require ``contrib.auth`` to be installed).
AUTHENTICATION_BACKENDS: list[str] = []


# ---- Logging --------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {"format": "[%(asctime)s] %(levelname)s %(name)s: %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "default"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django.db.backends": {"level": "WARNING"},
    },
}
