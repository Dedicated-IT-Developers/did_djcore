"""Benchmark-only settings: database path owned by benchmark launcher."""
import os
import sys
from pathlib import Path

root = Path(os.environ["DJCORE_BENCH_ROOT"])
if not (root / "benchmark-owned").is_file():
    raise RuntimeError("Benchmark requires its disposable directory marker")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "did_djcore/guided_docs/examples/API-sample"))
from did_djcore import *  # noqa: E402,F403
from did_djcore import INSTALLED_APPS as APPS  # noqa: E402
INSTALLED_APPS = [*APPS, "users"]
ROOT_URLCONF = "tests.performance_urls"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(root / "bench.sqlite3")}}
STATIC_ROOT = str(root / "staticfiles")
if os.environ["DJCORE_BENCH_MODE"] == "hybrid":
    REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] = (  # noqa: F405
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
        "did_djcore.auth.api_keys.APIKeyAuthentication",
    )
