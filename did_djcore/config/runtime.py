from __future__ import annotations

import os

from .env import load_environment

load_environment()

_raw = os.getenv("DJANGO_ENV", "dev").strip().lower()
ALIASES = {"local": "dev", "development": "dev", "production": "prod", "testing": "test"}

ENV = ALIASES.get(_raw, _raw)

if ENV not in {"dev", "prod", "test"}:
    raise RuntimeError(
        "DJANGO_ENV must be one of: dev, prod, test. "
        "Use an explicit supported environment name."
    )

IS_DEV = ENV == "dev"
IS_PROD = ENV == "prod"
IS_TEST = ENV == "test"
