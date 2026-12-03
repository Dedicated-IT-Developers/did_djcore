# DID-DJCore upgrade checkpoint

Status: IN PROGRESS. Do not publish or deploy this checkpoint as a release.

## Current verification (2026-12-03)

- Starting commit: `c0be48a7f53bc2239128fdca066d2a7ba7c030cc`.
- Local checkpoint: `87ab48dfe39a7530eb90ef26b21a8b76de1131c3` (`Migrate mailers and expose API retry timing`).
- Local checkpoint: `d3ccd4be462ab7b86dae264c609b29b8ac070893` (`Cover authentication and storage security flows`).
- Local checkpoint: `c785c8bea0357a28cf93cf6c4e6c7e7e8b35110e` (`Add hosting and upgrade guidance`).
- Local checkpoint: `ece83686f81a91d394797f2b6478b4583a2f3166` (`Verify Redis limiter integration`).
- Added test-only Django settings in `tests/settings.py`, using the bundled API sample custom user model, local-memory cache, and an isolated SQLite test database. No development `.env` or production service is required.
- Added initial rate-limit tests for normalized identifiers, private cache keys, fixed-window quota, fail-open/fail-closed cache errors, and concurrent first-bucket requests.
- Added WSGI and ASGI entry points to API and session examples; resolved previous Ruff findings.
- Commands run from repository root: `.venv/bin/python -m pytest -q` (8 passed, 0 failed, 0 skipped; no warnings); `.venv/bin/ruff check .` (passed).
- API example: `manage.py check` passed, `manage.py migrate --noinput` passed (no pending migrations), and `import config.wsgi, config.asgi` passed. Session example: the same checks and imports passed. Both were run with the repository `.venv` Python 3.12.14.
- Migrated generated email configuration in `did_djcore/settings/builder.py` from deprecated `EMAIL_*` settings to Django 6.1 `MAILERS`, while retaining the existing environment variable names. Console and SMTP mailer option shapes were verified.
- Added an explicit API rate-limit response helper that includes `Retry-After`; password-reset identifiers now use bounded Unicode case folding. Tests cover the response header.
- Built wheel and sdist with `python -m build`; both include API/session WSGI and ASGI entry points. Installed the wheel into an isolated target with `--no-deps`, imported the package, and checked the bundled example files.
- Added end-to-end tests in `tests/test_auth_flows.py`: session registration, activation, login, logout, password reset; API registration, login, profile, refresh rotation, logout, password-change refresh revocation, and role permission behavior.
- Added WSGI/ASGI proxy tests in `tests/test_http.py` for trusted chains, untrusted peers, malformed forwarding values, and an untrusted hop inside a chain. Added private-storage overlap/traversal and owner-authorized download tests in `tests/test_private_media.py`.
- Added shared-identifier rate-limit tests across distinct client-IP keys. Full local verification now passes: `.venv/bin/python -m pytest -q` (22 passed, no warnings) and `.venv/bin/ruff check .` (passed).
- Added `guided_docs/HOSTING.md` and linked it from `START-HERE.md` and the AI-agent index for production settings, database compatibility, proxy, private media, and provider-specific review.
- Added opt-in real-Redis tests in `tests/test_redis_integration.py`. A temporary isolated Redis 7 Alpine container on `127.0.0.1:6380` passed 3/3 integration tests; the container was removed afterward. With the temporary Redis URL, the complete suite passed 25 tests.
- The default `127.0.0.1:6379` had no server, but an isolated temporary Redis container was available for verification. Production Redis topology, TLS/authentication, hosting providers, legacy migration against an existing production database, and real provider deployments remain unverified.

Completed in this iteration:
- Added login and registration identifier budgets separate from network budgets to package session and API views.
- Hash package fixed-window limiter cache keys using Django salted_hmac.
- Namespaced session view budgets and API login/register network budgets.
- Trusted proxy middleware sets ASGI scope scheme after validating a trusted peer and protocol.
- Documented new knobs in START-HERE and changelog. Existing .env values override defaults.

Focused checks (Django 6.1.4, local memory cache, API sample): system check passed; 100 distinct invalid-credential login attempts from one IP returned 401; same identifier returned 20 x 401 then 429; raw target email absent in local memory cache keys. Trusted peer changed ASGI scheme to https and untrusted peer left it http.

Remaining before release:
- Maintain durable automated tests for session/API flows, cross-IP limits, Redis requests/outages, spoofing, and proxy/header cases.
- Review security of high shared-network defaults and endpoint-wide DRF rate limits; examples retain explicit older rate values. Assess denial-of-service tradeoffs and registration enumeration.
- Complete authentication flows, private storage security, database/Redis options, headers, media and cloud features in approved plan.
- Continue reconciling the remaining duplicated docs and run provider-specific integration and migration tests.
- Repeat wheel/sdist and installed-consumer checks for release candidates. Previous distributions do not include these changes.
- Verify real provider deployments separately. No real Redis, cPanel, Render, Windows/IIS, or existing database migration was tested here.
