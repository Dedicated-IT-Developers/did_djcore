"""Isolated, service-free settings for the package test suite."""

import os
from pathlib import Path
import sys

os.environ["DJANGO_ENV"] = "test"
os.environ["SECRET_KEY"] = "test-only-secret-do-not-use-outside-tests"
os.environ["ALLOWED_HOSTS"] = "testserver,localhost,127.0.0.1"
os.environ["CORE_PUBLIC_ORIGIN"] = "http://testserver"
os.environ["CORE_ENABLE_RATE_LIMITING"] = "true"
os.environ["CORE_ENABLE_REDIS"] = "false"
os.environ["CORE_REDIS_REQUIRED"] = "false"
os.environ["CORE_ENABLE_API"] = "true"
os.environ["DJANGO_BASE_DIR"] = str(Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "did_djcore" / "guided_docs" / "examples" / "API-sample"))

from did_djcore import *  # noqa: E402,F403
from did_djcore import (
    DATABASES as CORE_DATABASES,
    INSTALLED_APPS as CORE_INSTALLED_APPS,
    MIDDLEWARE as CORE_MIDDLEWARE,
)

INSTALLED_APPS = [*CORE_INSTALLED_APPS, "users"]
MIDDLEWARE = [
    middleware
    for middleware in CORE_MIDDLEWARE
    if middleware != "whitenoise.middleware.WhiteNoiseMiddleware"
]
ROOT_URLCONF = "tests.urls"
DATABASES = {**CORE_DATABASES, "default": {**CORE_DATABASES["default"], "NAME": str(Path(__file__).resolve().parent / "test.sqlite3")}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
