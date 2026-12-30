"""Production settings.

DEBUG is off, every transport-security setting is on. This is what
`manage.py check --deploy` and the test suite are held against, so a
regression here fails loudly before it ships.
"""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

DEBUG = False

# RFC 7518 section 3.2: an HS256 key must be at least 256 bits (32 bytes). A shorter key can be
# guessed offline, and then anyone can sign a token with any role, admin included.
if len(JWT_SIGNING_KEY.encode()) < 32:  # noqa: F405
    raise ImproperlyConfigured(
        "JWT_SIGNING_KEY must be at least 32 bytes. Generate one with: "
        "python -c 'import secrets; print(secrets.token_urlsafe(32))'"
    )

SECURE_SSL_REDIRECT = True
# Render's health probe calls over plain HTTP; a 301 there would mark the service down.
SECURE_REDIRECT_EXEMPT = [r"^health/$"]
# Render terminates TLS and forwards plain HTTP with X-Forwarded-Proto. Without this,
# request.is_secure() is False and the SSL redirect loops. Safe only because Render is the
# sole way in: a request that skips the proxy could forge this header.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# With DEBUG off, Django's default logging only emails ADMINS, which is empty: a 500 left no trace.
# The formatter leaves out the error message and the path (docs/SECURITY.md).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "server_error": {
            "()": "adapters.outbound.observability.error_log_formatter.ErrorLogFormatter"
        }
    },
    "handlers": {"server_errors": {"class": "logging.StreamHandler", "formatter": "server_error"}},
    # 5xx only: Django logs 4xx answers as warnings.
    "loggers": {"django.request": {"handlers": ["server_errors"], "level": "ERROR"}},
}
