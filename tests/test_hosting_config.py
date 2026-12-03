from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_production_settings_build_with_explicit_hosting_values(tmp_path):
    environment = os.environ.copy()
    for name in (
        "DJANGO_ENV",
        "SECRET_KEY",
        "ALLOWED_HOSTS",
        "CORE_PUBLIC_ORIGIN",
        "DB_ENGINE",
        "DB_NAME",
        "CORE_ENABLE_RATE_LIMITING",
        "CORE_ENABLE_REDIS",
        "CORE_REDIS_REQUIRED",
        "REDIS_URL",
        "EMAIL_BACKEND",
        "EMAIL_HOST",
        "EMAIL_USE_TLS",
        "EMAIL_USE_SSL",
        "EMAIL_USER",
        "EMAIL_PASSWORD",
    ):
        environment.pop(name, None)
    environment.update(
        {
            "DJANGO_ENV": "prod",
            "SECRET_KEY": "disposable-hosting-check-secret",
            "ALLOWED_HOSTS": "example.test",
            "CORE_PUBLIC_ORIGIN": "https://example.test",
            "DB_ENGINE": "django.db.backends.postgresql",
            "DB_NAME": "disposable_check",
            "CORE_ENABLE_RATE_LIMITING": "true",
            "CORE_ENABLE_REDIS": "true",
            "CORE_REDIS_REQUIRED": "true",
            "REDIS_URL": "rediss://redis.example.test:6380/0",
            "EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "EMAIL_HOST": "smtp.example.test",
            "EMAIL_USE_TLS": "true",
            "EMAIL_USE_SSL": "false",
            "EMAIL_USER": "no-reply@example.test",
            "EMAIL_PASSWORD": "disposable-password-placeholder",
            "DJANGO_BASE_DIR": str(tmp_path),
        }
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import did_djcore; assert 'MAILERS' in did_djcore.__dict__; print('production settings built')",
        ],
        cwd=Path(__file__).resolve().parents[1],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "production settings built" in result.stdout


def test_production_settings_reject_wildcard_host_when_exact_hosts_required(tmp_path):
    environment = os.environ.copy()
    environment.update(
        {
            "DJANGO_ENV": "prod",
            "SECRET_KEY": "disposable-hosting-check-secret",
            "ALLOWED_HOSTS": ".example.test",
            "CORE_PUBLIC_ORIGIN": "https://example.test",
            "DB_ENGINE": "django.db.backends.postgresql",
            "DB_NAME": "disposable_check",
            "CORE_ENABLE_REDIS": "true",
            "CORE_REDIS_REQUIRED": "true",
            "REDIS_URL": "rediss://redis.example.test:6380/0",
            "DJANGO_BASE_DIR": str(tmp_path),
        }
    )
    result = subprocess.run(
        [sys.executable, "-c", "import did_djcore"],
        cwd=Path(__file__).resolve().parents[1],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "exact hostnames" in result.stderr
