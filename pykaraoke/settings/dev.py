"""Local development settings.

DEBUG is on, secure-cookie and HTTPS-only settings are off: a plain
`http://localhost` dev server has no TLS to redirect to or protect a
cookie over.
"""

from .base import *  # noqa: F403
from .base import env

DEBUG = True

ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=True)

# `python -m http.server 5500 -d frontend` serves the pages on this origin.
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:5500"])

# The reset link opens the page on the local frontend, served by the command in the comment above.
FRONTEND_ORIGIN = env("FRONTEND_ORIGIN", default="http://localhost:5500")

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
