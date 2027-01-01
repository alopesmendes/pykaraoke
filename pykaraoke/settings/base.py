"""
Shared Django settings for pykaraoke.

Never used directly: DJANGO_SETTINGS_MODULE points at dev.py or prod.py,
which both start with `from .base import *` and then set DEBUG and the
security block for their environment. Nothing environment-specific lives
here, DEBUG included.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/6.1/ref/settings/
"""

from datetime import timedelta
from pathlib import Path

import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Twelve-factor config: this file declares *what* to configure, never the
# values. .env is gitignored and never read by Claude (see .claude/settings.json).
# In CI and production, real environment variables take over and read_env()
# is a no-op if no .env file exists.
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")


# SECURITY WARNING: keep the secret key used in production secret!
# No default on purpose: a fresh clone with no .env fails loudly at startup
# instead of silently booting on a weak, guessable key.
SECRET_KEY = env("DJANGO_SECRET_KEY")

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])

# Origins allowed to send unsafe requests from outside the site, with their scheme,
# e.g. https://pykaraoke-dev.onrender.com. Empty means no cross-origin POSTs.
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# Origins allowed to call the JSON API from a browser on another origin, with their scheme.
# Empty means no cross-origin calls. dev.py sets the local frontend as the default.
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

# The frontend origin, e.g. https://pykaraoke.onrender.com. The reset link is this plus
# /reset-password.html, with the token after the #, so the server never sees it.
# Blank: reset emails are off.
FRONTEND_ORIGIN = env("FRONTEND_ORIGIN", default="")

# The OpenAPI schema and Swagger UI list every endpoint. Off unless the environment
# turns them on; dev.py turns them on by default.
ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=False)


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    "rest_framework_simplejwt.token_blacklist",
    "adapters.outbound.db.karaoke",
    "adapters.inbound.cli",
]

JWT_SIGNING_KEY = env("JWT_SIGNING_KEY")

SIMPLE_JWT = {
    "ALGORITHM": "HS256",
    "SIGNING_KEY": JWT_SIGNING_KEY,
    "ISSUER": "pykaraoke",
    "AUDIENCE": "pykaraoke",
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=10),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "USER_ID_FIELD": "username",
    "USER_ID_CLAIM": "sub",
    "TOKEN_TYPE_CLAIM": "typ",  # nosec B105 - JWT claim name, not a password
}

# Django REST Framework builds the OpenAPI schema from its views. drf-spectacular
# reads that schema and serves it, with Swagger UI, under /api/ (see adapters/inbound/api/).
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # A database outage answers 503 JSON, not Django's HTML 500 page (see the module for why).
    "EXCEPTION_HANDLER": "adapters.inbound.api.exception_handler.api_exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "pykaraoke API",
    "DESCRIPTION": "Karaoke night sign-ups. Served only while ENABLE_API_DOCS is on.",
    "VERSION": "0.1.0",
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Serves collected static files straight from gunicorn: no CDN, no nginx.
    # Must sit right after SecurityMiddleware so it runs before anything else.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # Answers the browser's cross-origin requests from the frontend. Before CommonMiddleware,
    # so preflight OPTIONS requests are answered before anything else runs.
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "pykaraoke.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "pykaraoke.wsgi.application"


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases
#
# No, or empty, DATABASE_URL in .env -> SQLite, zero setup. Set it once
# docker-compose.yml is up to switch to Postgres with no code change.
#
# env.db(..., default=...) only falls back when the key is absent. A key
# present but blank ("DATABASE_URL=") is not absent, so it must be checked
# for explicitly, or the empty string parses into an unusable ENGINE=''.

_database_url = env("DATABASE_URL", default="")
DATABASES = {
    "default": env.db_url_config(_database_url or f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = "fr"

# French is the default, Japanese the second language. Both are offered
# by LocaleMiddleware based on the browser's Accept-Language header.
LANGUAGES = [
    ("fr", "Français"),
    ("ja", "日本語"),
]

LOCALE_PATHS = [BASE_DIR / "locale"]

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "static/"

# `collectstatic` copies every app's static files here. WhiteNoise serves this
# directory, so it must exist before a production run (see docs/SETUP.md).
STATIC_ROOT = BASE_DIR / "staticfiles"

# Django 5.1+ reads storage backends from STORAGES. The old STATICFILES_STORAGE
# setting is ignored by Django 6.1, so setting it would silently do nothing.
# The manifest adds a content hash to each filename, so browsers can cache
# forever and a changed file gets a new URL.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/
#
# Django 6.1 replaced EMAIL_BACKEND/EMAIL_HOST/... with the MAILERS dict.
# django-environ's env.email_url() still only understands the old flat keys,
# so its result is mapped into MAILERS by hand. No, or empty, EMAIL_URL in
# .env -> console backend (mail prints to the terminal instead of sending).
# See DATABASE_URL above: a key present but blank is not absent, so
# default=... alone will not catch it.

_email_url = env("EMAIL_URL", default="")
_email_config = env.email_url_config(_email_url or "consolemail://")
_email_options = {
    "host": _email_config.get("EMAIL_HOST"),
    "port": _email_config.get("EMAIL_PORT"),
    "username": _email_config.get("EMAIL_HOST_USER"),
    "password": _email_config.get("EMAIL_HOST_PASSWORD"),
    "use_tls": _email_config.get("EMAIL_USE_TLS"),
}

MAILERS = {
    "default": {
        "BACKEND": _email_config["EMAIL_BACKEND"],
        "OPTIONS": {k: v for k, v in _email_options.items() if v not in (None, "")},
    },
}


# Security
# https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/
#
# These two hold regardless of environment. Everything DEBUG-dependent
# (SSL redirect, secure cookies, HSTS) is set in dev.py / prod.py instead.

SESSION_COOKIE_HTTPONLY = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"


# Song lengths. Empty means "not configured": the singer types the length by hand instead.
# Keys come from the environment only, never from the repo. See .env.example.
YOUTUBE_API_KEY = env("YOUTUBE_API_KEY", default="")

# Shared secret of the sheet's script: it lets the script push the sign-up rows to the import
# route, and nothing else. Blank means no script can push. See .env.example and docs/SECURITY.md.
KARAOKE_SYNC_TOKEN = env("KARAOKE_SYNC_TOKEN", default="")


# Verification codes by email, through Brevo's HTTPS API (Render's free plan blocks SMTP).
# With DEBUG off, email is off until both values are set; with DEBUG on, the code goes to the
# terminal or to mailpit instead. EMAIL_FROM must be a sender verified in Brevo. See .env.example.
# A key present but blank is the same as absent here.
BREVO_API_KEY = env("BREVO_API_KEY", default="")
EMAIL_FROM = env("EMAIL_FROM", default="")
