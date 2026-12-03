# DID-DJCore upgrade checkpoint

Status: IN PROGRESS. Do not publish or deploy this checkpoint as a release.

## Current verification (2026-12-03)

- Starting commit: `c0be48a7f53bc2239128fdca066d2a7ba7c030cc`.
- Added test-only Django settings in `tests/settings.py`, using the bundled API sample custom user model, local-memory cache, and an isolated SQLite test database. No development `.env` or production service is required.
- Added initial rate-limit tests for normalized identifiers, private cache keys, fixed-window quota, fail-open/fail-closed cache errors, and concurrent first-bucket requests.
- Added WSGI and ASGI entry points to API and session examples; resolved previous Ruff findings.
- Commands run from repository root: `.venv/bin/python -m pytest -q` (6 passed, 0 failed, 0 skipped; eight Django email-setting deprecation warnings); `.venv/bin/ruff check .` (passed).
- API example: `manage.py check` passed and `manage.py migrate --noinput` passed (no pending migrations). Session example: check passed, migration command passed (no pending migrations), and `import config.wsgi, config.asgi` passed. Both were run with the repository `.venv` Python 3.12.14.
- The eight `RemovedInDjango2028Warning` warnings identify the package's legacy `EMAIL_*` settings generated in `did_djcore/settings/builder.py`; they are package compatibility warnings, not test-only settings. Migration to Django `MAILERS` has not been implemented.
- Not yet verified: end-to-end API/session authentication, shared-network identifier budgets across IPs, real Redis concurrency/outage behavior, WSGI/ASGI proxy spoofing and malformed chains, private media authorization, hosting providers, legacy database migration, installed-wheel consumer and archive contents.

Completed in this iteration:
- Added login and registration identifier budgets separate from network budgets to package session and API views.
- Hash package fixed-window limiter cache keys using Django salted_hmac.
- Namespaced session view budgets and API login/register network budgets.
- Trusted proxy middleware sets ASGI scope scheme after validating a trusted peer and protocol.
- Documented new knobs in START-HERE and changelog. Existing .env values override defaults.

Focused checks (Django 6.1.4, local memory cache, API sample): system check passed; 100 distinct invalid-credential login attempts from one IP returned 401; same identifier returned 20 x 401 then 429; raw target email absent in local memory cache keys. Trusted peer changed ASGI scheme to https and untrusted peer left it http.

Remaining before release:
- Add durable automated tests for both session and API, across IPs, concurrent Redis requests, outages, Retry-After, spoofing and all proxy/header cases.
- Review security of high shared-network defaults and endpoint-wide DRF rate limits; examples retain explicit older rate values. Assess denial-of-service tradeoffs and registration enumeration.
- Complete authentication flows, private storage security, database/Redis options, headers, media and cloud features in approved plan.
- Consolidate and reconcile all docs and agent guidance, create hosting guides, run integration and migration tests.
- Build and inspect wheel/sdist and test installed consumer. Previous distributions do not include these changes.
- Verify real provider deployments separately. No real Redis, cPanel, Render, Windows/IIS, or existing database migration was tested here.
