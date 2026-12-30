"""The production settings refuse a JWT signing key shorter than 256 bits (RFC 7518 section 3.2)."""

import os
import subprocess
import sys

from django.conf import settings

CHECK = "import django; django.setup()"


def load_prod_settings_with_key(key: str) -> subprocess.CompletedProcess:
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "pykaraoke.settings.prod",
        "JWT_SIGNING_KEY": key,
    }
    # Fixed argv: no outside input reaches the command.
    return subprocess.run(  # noqa: S603
        [sys.executable, "-c", CHECK],
        cwd=settings.BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_prod_refuses_a_signing_key_shorter_than_32_bytes():
    result = load_prod_settings_with_key("change-me")

    assert result.returncode != 0
    assert "JWT_SIGNING_KEY must be at least 32 bytes" in result.stderr


def test_prod_accepts_a_generated_32_byte_key():
    key = "k" * 43  # what secrets.token_urlsafe(32) produces

    result = load_prod_settings_with_key(key)

    assert result.returncode == 0, result.stderr
