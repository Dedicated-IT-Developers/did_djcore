# DID-DJCore

DID-DJCore is a reusable Django foundation. Import its core settings in each project and configure shared behavior through environment variables in `.env`. Keep each project’s settings focused on its own apps, URLs, and integrations.

## Install

```bash
python -m pip install "did-djcore"
# Add API/JWT and Redis features when needed:
python -m pip install "did-djcore[full]"
```

API-only projects can install `did-djcore[api]`; Redis-only projects can install `did-djcore[redis]`.

## Minimal settings

```python
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

from did_djcore import *  # noqa: F403,E402

INSTALLED_APPS += ["users"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
```

DID-DJCore loads `.env` values without overriding variables supplied by the process environment. Keep secrets out of source control. Add only application-owned configuration to the project settings module.

## Guided documentation

The `did_djcore/guided_docs/` directory is included in both the source archive and installed wheel. It contains the API, session, security, deployment, and AI-agent guides, plus runnable examples. Start with [`did_djcore/guided_docs/README.md`](did_djcore/guided_docs/README.md).

## Optional auth URLs

```python
from django.urls import include, path

urlpatterns = [
    path("auth/", include("did_djcore.auth.urls")),
    path("api/auth/", include("did_djcore.auth.api_urls")),
]
```

Enable only the routes and optional dependencies your project uses. API routes require `CORE_ENABLE_API=true` and the `[api]` extra.

## Updating projects

Projects depend on the package rather than copying its shared settings and security implementation:

```bash
python -m pip install --upgrade did-djcore
```

Review the changelog and guided docs after upgrades, then run Django system checks and the project’s own tests. DID-DJCore keeps the source package’s Django migration label for compatibility; do not install the old and new distributions in the same environment.

## License and origin

DID-DJCore is derived from `django-project-core-settings` 1.0.4. See [NOTICE](NOTICE), [UPSTREAM_CHANGELOG.md](UPSTREAM_CHANGELOG.md), and [LICENSE](LICENSE).
