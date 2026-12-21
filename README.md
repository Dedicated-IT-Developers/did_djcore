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

## Version-matched documentation

The single documentation entry point is
[`did_djcore/guided_docs/START-HERE.md`](https://github.com/Dedicated-IT-Developers/did_djcore/blob/v1.1.0/did_djcore/guided_docs/START-HERE.md).
It links to the general, API, session, hybrid, configuration, hosting,
security, and AI-agent guides. The same `guided_docs/` directory is included in the wheel
and source distribution. In an installed consumer, locate documentation that
matches the installed package—not a checkout or an unversioned website—with:

```bash
python -c "import importlib.metadata; print(importlib.metadata.version('did-djcore'))"
python -c "from importlib.util import find_spec; from pathlib import Path; spec=find_spec('did_djcore'); print(Path(next(iter(spec.submodule_search_locations))) / 'guided_docs' / 'START-HERE.md')"
```

Use `AI agent docs/AGENT-QUICK-REFERENCE.md` for agent routing and copy
`guided_docs/AGENTS.md` to a consumer project as its template. Configuration
defaults and accepted environment values are authoritative only in
`guided_docs/CONFIGURATION.md`; workflow guides contain contextual examples.

The public documentation links in this `1.1.0` README are anchored to the
published `v1.1.0` tag. This working tree contains unreleased 1.2.0 candidate
changes; they do not alter the published tag or its artifacts. Use the installed
package's version-matched guides, and do not treat this tree as a released 1.2.0
package. Release preparation and publication require separate authorization.

## Optional auth URLs

```python
from django.urls import include, path

urlpatterns = [
    path("auth/", include("did_djcore.auth.urls")),
    path("api/auth/", include("did_djcore.auth.api_urls")),
]
```

Enable only the routes and optional dependencies your project uses. API routes require `CORE_ENABLE_API=true` and the `[api]` extra. For both browser sessions and API JWTs, follow the [hybrid guide](https://github.com/Dedicated-IT-Developers/did_djcore/blob/v1.1.0/did_djcore/guided_docs/README-HYBRID.md).

## Updating projects

Projects depend on the package rather than copying its shared settings and security implementation:

```bash
python -m pip install --upgrade did-djcore
```

Review the changelog and guided docs after upgrades, then run Django system checks and the project’s own tests. DID-DJCore keeps the source package’s Django migration label for compatibility; do not install the old and new distributions in the same environment.

## License and origin

DID-DJCore is derived from `django-project-core-settings` 1.0.4. See
[NOTICE](https://github.com/Dedicated-IT-Developers/did_djcore/blob/v1.1.0/NOTICE),
[UPSTREAM_CHANGELOG.md](https://github.com/Dedicated-IT-Developers/did_djcore/blob/v1.1.0/UPSTREAM_CHANGELOG.md),
and [LICENSE](https://github.com/Dedicated-IT-Developers/did_djcore/blob/v1.1.0/LICENSE).

## Documentation audiences (unreleased Phase 1)

Package maintainers: start with docs/MAINTAINERS.md, root AGENTS.md and ROADMAP.md.
Consumer developers: use the installed package's guided_docs/START-HERE.md and
FOUNDATION.md supplement. Package version metadata remains 1.1.0 during this
working-tree phase; these changes are not the published 1.1.0 artifacts.
