# DID-DJCore feature inventory (working-tree candidate)

This inventory distinguishes the **published 1.1.0 contract** from additions in
this uncommitted 1.2.0 development branch. It is documentation, not release
approval. For a consumer, always use the guides bundled with the installed
version; this working-tree guide must not be read as a feature claim about the
published 1.1.0 artifacts.

Applicability: ?Session? means package browser/session flows; ?API? means the
package JWT/DRF endpoints; ?Hybrid? means both configured in one Django project.
Consumer-owned endpoints or custom authentication classes require the consumer
to integrate the documented hooks/policy explicitly.

## Implemented in published 1.1.0

| Feature | Public API / environment | Default | Session / API / hybrid | Introduced | Documentation | Verification |
|---|---|---|---|---|---|---|
| Environment profiles, `.env`, minimal settings builder | `from did_djcore import *`; `DJANGO_ENV`, `DJANGO_BASE_DIR`, `CORE_CONFIG`; public helpers in `FOUNDATION.md` | `dev`; process environment overrides `.env`; `local` aliases `dev` | All | 1.0.0; current config contract 1.1.0 | `START-HERE.md`, `CONFIGURATION.md`, `FOUNDATION.md` | Builder/env tests and documentation checks; artifact install check required for release |
| Secure Django defaults and diagnostics | `validate_settings()`, Django system checks; `SECRET_KEY`, `DEBUG`, hosts, origins, cookie/security settings | Dev/test convenience; production requires explicit secure configuration | All | 1.0.0?1.1.0 | `CONFIGURATION.md`, `HOSTING.md` | Django check and configuration tests passed locally; provider TLS/proxy checks pending |
| Database URL and connection options | `DATABASE_URL`, `DB_*`, PostgreSQL `DB_SSLMODE`, MySQL `DB_SSL_*`, `DB_CHARSET`, `DB_CONNECT_TIMEOUT` | SQLite local default; explicit `DB_*` overrides URL components | All | 1.0.0?1.1.0 | `CONFIGURATION.md`, `HOSTING.md` | Unit/config tests passed; PostgreSQL/MySQL current-candidate final verification pending |
| Session authentication and account flows | `did_djcore.auth.urls`; `AUTH_*` controls | Email login; public registration/resend enabled for compatibility | Session, Hybrid | 1.0.0?1.1.0 | `README-SESSION.md`, `README-HYBRID.md` | Auth regression tests in full local suite |
| JWT/API authentication, API keys, CORS | `CORE_ENABLE_API`, `CORE_ENABLE_API_KEYS`, `CORE_ENABLE_CORS`; API URL include | Disabled unless enabled; JWT DRF defaults when enabled | API, Hybrid | 1.0.0?1.1.0 | `README-API.md`, `README-HYBRID.md`, `AUTH-API.md` | Auth/API-key regression tests in full local suite |
| Activation and one-time initial password setup | `AUTH_VERIFY_HOURS`, `send_initial_password_setup()`; public registration/resend flags | Existing activation preserved; invitations are explicit consumer service calls | Session, API completion; Hybrid | 1.1.0 | `README-SESSION.md`, `README-API.md`, `AUTH-EXTENSIONS.md` | Existing invitation tests pass locally; real multi-DB concurrency is an external gate |
| Rate limits and Redis | `AUTH_*_RATE`, `API_*_RATE`, `CORE_ENABLE_REDIS`, `CORE_REDIS_REQUIRED`, `REDIS_*` | Package fixed windows; production fails closed when Redis required | All, with API also using DRF throttles | 1.0.0?1.1.0 | `CONFIGURATION.md`, `RATE-LIMITING.md` | Dedicated Redis suite passed in Phase 6; provider topology/TLS pending |
| Logging and security audit baseline | Django `LOGGING`, `core.security` JSON audit | Existing console/security handlers | All | 1.0.0?1.1.0 | `LOGGING.md`, `HOSTING.md` | Logging regression tests; external sink behavior deployment-owned |
| Private filesystem media boundary | `CORE_PRIVATE_MEDIA_ROOT`, private storage alias, `mark_private_response()` | Explicit use required; public media unchanged | All | 1.1.0 | `HOSTING.md`, `README.md` | Private media tests in full suite; host/CDN/ACL inspection pending |

## Implemented in working tree; not in published 1.1.0

| Feature | Public API / environment | Default | Session / API / hybrid | Version status | Documentation | Verification |
|---|---|---|---|---|---|---|
| Configuration validation and override API contract | `configure()`, `build_settings()`, `validate_settings()`, `CORE_OVERRIDES` | Existing 1.1.0 settings import remains; validation timing varies by builder/Django check/manual call | All | Candidate 1.2.0, unreleased | `FOUNDATION.md`, `CONFIGURATION.md` | Configuration tests and Django check passed locally |
| Registration extension fields/hooks | `CORE_REGISTRATION_FORM`; `RegistrationFields`; `register_user(..., registration_fields=...)` | None; existing email registration remains | Session/API; hybrid | Candidate 1.2.0, unreleased | `AUTH-EXTENSIONS.md` | Focused/full package suite previously passed; external DB races pending |
| Transactional password completion and post-commit hooks | `CORE_PASSWORD_TRANSACTION_HOOKS`, `CORE_PASSWORD_COMMIT_HOOKS`, `PasswordCompletion` | No hooks | Session/API setup/change/reset | Candidate 1.2.0, unreleased | `AUTH-EXTENSIONS.md` | Hook rollback/order/redaction tests in package suite |
| Username-or-email login | `CORE_AUTH_LOGIN_MODE=email_or_username` | Email-only | Session/JWT API; Hybrid | Candidate 1.2.0, unreleased | `AUTH-EXTENSIONS.md`, `README-HYBRID.md` | Collision/inactive/custom-user tests in package suite |
| Multi-minute and first-attempt rate windows | `5/10m`, `CORE_RATE_LIMIT_WINDOW_MODE`, `API_RATE_LIMIT_WINDOW_MODE` | Existing package fixed window and DRF sliding window | All | Candidate 1.2.0, unreleased | `RATE-LIMITING.md`, `CONFIGURATION.md` | Dedicated Redis integration and concurrency suite passed locally; external provider pending |
| Forced password change and account revocation | `CORE_ACCOUNT_LIFECYCLE_ENABLED`, `CORE_PASSWORD_CHANGE_FIELD`; lifecycle services | Disabled; no model migration | Session/API/hybrid on supported middleware/auth classes | Candidate 1.2.0, unreleased | `LIFECYCLE.md` | SQLite lifecycle/auth regression tests in full suite; PostgreSQL/MySQL lock races pending |
| Optional JSON/file logging and request IDs | `CORE_LOG_FORMAT`, `CORE_LOG_FILE`, `CORE_REQUEST_ID_ENABLED`, related limits | Text app console, existing security JSON; request ID/file off | All | Candidate 1.2.0, unreleased | `LOGGING.md` | Redaction/correlation/rotation tests in full suite; multiworker rotation not supported |
| Performance baseline tooling | `tests.benchmark_*` commands; no runtime setting added | No runtime optimization retained | Session/API/hybrid test profiles | Candidate 1.2.0, unreleased | `PERFORMANCE.md` | 18/18 benchmark scenarios recorded; synthetic SQLite/test-client scope only |

## Planned / not implemented

| Feature | Planned API / setting | Default/status | Applicability | Version | Documentation / verification |
|---|---|---|---|---|---|
| Disposable consumer integration pilots | No package API; isolated test-only installs | Partial: consumer B fresh-copy checks passed with 1.1.0 and candidate (Django check, fresh SQLite migrations, full suite 83 passed/1 MySQL-only skip each); synthetic account/password/setup/API-key state was preserved from the baseline DB. Consumer A requires MySQL; pilot blocked without a dedicated disposable service. Package PostgreSQL/MariaDB/Redis jobs passed, but consumer-level API/hybrid, security and performance matrix is incomplete | Session/API/hybrid | Phase 7 in progress; unreleased candidate | `docs/CONSUMER-INTEGRATION-PLAN.md`; SQLite-only application evidence; no full acceptance claim |
| Final PostgreSQL/MySQL candidate integration and concurrency matrix | Existing supported drivers/settings; no new public setting planned | Pending service availability | All | Release gate | Disposable services required; SQLite is not a substitute |
| Production multi-worker/host performance and proxy/log retention review | No package API planned | Pending representative host | All | Release gate | `PERFORMANCE.md`, `HOSTING.md`; not covered by local synthetic benchmarks |
| Database-backed audit storage and health/readiness endpoints | No API committed | Deferred; no concrete requirement justified | Deployment-specific | Later proposal only | Separate retention, access, timeout and transaction design required |
