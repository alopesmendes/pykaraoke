"""Settings the hosting platform depends on.

Prod settings are what the suite runs on, so most checks read them directly.
The env-driven checks reload a settings module with a patched environment,
then reload it again afterwards so later tests see the real values.
"""

import importlib
import logging
import re
from io import StringIO

import pytest
from django.conf import settings
from django.urls import path


def boom(_request, who: str):
    raise RuntimeError(f"cannot load {who}")


# Only used by the error log test, through `pytest.mark.urls`.
urlpatterns = [path("boom/<str:who>/", boom)]


def test_prod_trusts_the_proxy_for_https() -> None:
    """Render terminates TLS and forwards plain HTTP. Without this header,
    request.is_secure() is False and SECURE_SSL_REDIRECT loops forever."""
    assert settings.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")


def test_a_request_the_proxy_forwarded_as_https_is_not_redirected(client) -> None:
    response = client.get("/admin/login/", headers={"X-Forwarded-Proto": "https"})

    assert response.status_code == 200


def test_prod_exempts_the_health_probe_from_the_https_redirect() -> None:
    assert any(re.match(pattern, "health/") for pattern in settings.SECURE_REDIRECT_EXEMPT)


def test_csrf_trusted_origins_are_read_from_the_environment(monkeypatch) -> None:
    monkeypatch.setenv("CSRF_TRUSTED_ORIGINS", "https://a.example.com,https://b.example.com")
    base = importlib.reload(importlib.import_module("pykaraoke.settings.base"))
    try:
        assert base.CSRF_TRUSTED_ORIGINS == [
            "https://a.example.com",
            "https://b.example.com",
        ]
    finally:
        monkeypatch.undo()
        importlib.reload(base)


def test_api_docs_are_off_in_prod_by_default() -> None:
    assert settings.ENABLE_API_DOCS is False


def test_api_docs_are_on_in_dev_by_default(monkeypatch) -> None:
    monkeypatch.delenv("ENABLE_API_DOCS", raising=False)
    dev = importlib.reload(importlib.import_module("pykaraoke.settings.dev"))
    try:
        assert dev.ENABLE_API_DOCS is True
    finally:
        monkeypatch.undo()
        importlib.reload(dev)


def test_prod_allows_no_cross_origin_calls_by_default() -> None:
    assert settings.CORS_ALLOWED_ORIGINS == []


def test_cors_origins_are_read_from_the_environment(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://a.example.com,https://b.example.com")
    base = importlib.reload(importlib.import_module("pykaraoke.settings.base"))
    try:
        assert base.CORS_ALLOWED_ORIGINS == ["https://a.example.com", "https://b.example.com"]
    finally:
        monkeypatch.undo()
        importlib.reload(base)


def test_dev_allows_the_local_frontend_by_default(monkeypatch) -> None:
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)
    dev = importlib.reload(importlib.import_module("pykaraoke.settings.dev"))
    try:
        assert dev.CORS_ALLOWED_ORIGINS == ["http://localhost:5500"]
    finally:
        monkeypatch.undo()
        importlib.reload(dev)


def test_no_spotify_credentials_are_read() -> None:
    assert not hasattr(settings, "SPOTIFY_CLIENT_ID")
    assert not hasattr(settings, "SPOTIFY_CLIENT_SECRET")


@pytest.mark.urls(__name__)
def test_prod_writes_a_server_error_to_the_log_without_personal_data(client) -> None:
    """With DEBUG off, Django's default logging writes nothing, so Render showed no trace."""
    [handler] = logging.getLogger("django.request").handlers
    log = StringIO()
    previous = handler.setStream(log)
    client.raise_request_exception = False
    try:
        response = client.get("/boom/marie/", secure=True)
    finally:
        handler.setStream(previous)

    assert response.status_code == 500
    assert "status=500 method=GET route=boom/<str:who>/" in log.getvalue()
    assert "builtins.RuntimeError" in log.getvalue()
    assert "marie" not in log.getvalue()


def test_the_frontend_origin_is_blank_in_prod_by_default(monkeypatch) -> None:
    monkeypatch.delenv("FRONTEND_ORIGIN", raising=False)
    base = importlib.reload(importlib.import_module("pykaraoke.settings.base"))
    try:
        assert base.FRONTEND_ORIGIN == ""
    finally:
        monkeypatch.undo()
        importlib.reload(base)


def test_the_frontend_origin_is_read_from_the_environment(monkeypatch) -> None:
    monkeypatch.setenv("FRONTEND_ORIGIN", "https://karaoke.example")
    base = importlib.reload(importlib.import_module("pykaraoke.settings.base"))
    try:
        assert base.FRONTEND_ORIGIN == "https://karaoke.example"
    finally:
        monkeypatch.undo()
        importlib.reload(base)


def test_dev_points_the_reset_link_at_the_local_frontend(monkeypatch) -> None:
    monkeypatch.delenv("FRONTEND_ORIGIN", raising=False)
    dev = importlib.reload(importlib.import_module("pykaraoke.settings.dev"))
    try:
        assert dev.FRONTEND_ORIGIN == "http://localhost:5500"
    finally:
        monkeypatch.undo()
        importlib.reload(dev)
