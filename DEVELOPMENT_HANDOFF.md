# DID-DJCore upgrade checkpoint

Status: stable `1.0.0` was published on 2026-12-07. The current `work` branch
proposes package version `1.1.0` for review; it has not been tagged, released,
merged, deployed, or uploaded to PyPI. The current status and verification
supersede older release-planning notes below.

Requirement-by-requirement status is maintained in
`DEVELOPMENT_CHECKLIST.md`; this file records the detailed evidence and
checkpoint history.

## Current 1.1.0 review checkpoint (updated 2026-12-13)

- Starting commit: stable source `8a91c057dc4cb47434ec66d3a0e28d455f47723b`.
- Branch: `work`; PR #1 is open and draft, based on `main`. The current remote
  head is recorded with the GitHub Actions result below.
- Published stable metadata was verified from GitHub: `v1.0.0` is a stable
  release published 2026-12-07 with the wheel and sdist uploaded. This corrects
  older sections below that describe the stable release as pending.
- Proposed 1.1.0 changes add independent public registration and activation
  resend controls, purpose-separated one-time initial-password invitations
  for session/API workflows, a backward-compatible migration field, audit URL
  token redaction, and hybrid authentication documentation.
- Existing password activation behavior remains intact. Migration
  `0003_pendingactivation_requires_password_setup` adds a boolean with default
  `False`, preserving old pending rows as normal activation records and
  preserving user password hashes and the legacy app/migration label.
- `send_initial_password_setup()` is a trusted integration point: the
  consumer must authorize the invite and own duplicate-account, tenant, role,
  and custom email-verification policy. It accepts only a persisted inactive
  user with an unusable password. The API completion endpoint does not issue
  JWTs; users sign in separately. A successful invitation is single-use.
- Invitation completion verifies the signed purpose/expiry and then locks the
  user and pending-invitation rows before changing credentials or consuming
  state. This avoids checking a stale pre-lock snapshot under repeatable-read
  isolation. SQLite regression coverage verifies that the service requests
  row locking. The two-worker behavior is verified against disposable
  PostgreSQL and MariaDB in the GitHub Actions run recorded below.
- Package audit events now redact uid/token path segments for activation,
  password reset, and invitation routes. Consumer web-server, reverse-proxy,
  CDN, analytics, and mail-link-scanner logs are external boundaries and have
  not been tested here.
- Verification on this review: `pytest -q -rs` **79 passed, 8 skipped**; Ruff passed;
  Django system check reported no issues; `makemigrations --check --dry-run`
  reported no changes. Skips in the unconfigured full run: four opt-in Redis
  tests, two disposable database tests, and two artifact-enabled docs tests.
- The artifact-enabled documentation suite passed **10 tests, 0 skipped** on
  the final review distributions. The wheel and sdist were rebuilt from
  source commit `38f1b04f71d585569c69ad4b14169eccde7a44de` with:
  `.venv/bin/python -m build --no-isolation --sdist --wheel --outdir
  /tmp/did-djcore-1.1.0-final-20261212`.
- Final review artifacts (not uploaded):
  `did_djcore-1.1.0-py3-none-any.whl`, 185,047 bytes, SHA-256
  `492362c20bcc586be9d67f08217f01597356a5d16aba227892b3375d6b1d9f39`, at
  `/tmp/did-djcore-1.1.0-final-20261212/did_djcore-1.1.0-py3-none-any.whl`;
  `did_djcore-1.1.0.tar.gz`, 165,794 bytes, SHA-256
  `a6ffbf354afafbfd04cfb3888c1ac982a08828f8d975d5b128a82015ba48690e`, at
  `/tmp/did-djcore-1.1.0-final-20261212/did_djcore-1.1.0.tar.gz`.
  Both passed `twine check --strict`. Archive inspection confirmed migrations,
  templates/static content, API/session examples, and human/AI docs; no
  bytecode, cache, or SQLite artifacts were present.
- The artifact-aware documentation tests passed **10/10** with
  `DID_DJCORE_DIST_DIR` and `DID_DJCORE_WHEEL_PATH` set. Reinstalled the exact
  wheel into the existing isolated consumer venv and ran `pip check` (no
  broken requirements); the separate clean-target documentation test located
  and read version-matched human/AI docs without importing the package or
  Django settings. API and session examples extracted from that installed
  wheel passed `manage.py check`, `migrate --noinput`, and WSGI/ASGI imports.
- The opt-in old-consumer upgrade test previously passed against a fresh PostgreSQL
  16.16 container with psycopg 3.3.9 (**1 passed, 1 deselected**) and a fresh
  MariaDB 11.8.10 container with PyMySQL 1.2.4 (**1 passed, 1 deselected**).
  Each used a randomly generated test-only credential, a `localhost` mapped
  port, a newly created labeled container, and a unique generated test database;
  the test database was verified dropped and only the newly created container
  was removed. The upgraded consumer preserved the old password hash and
  pending activation record, applied migration `0003`, and authenticated by
  API login. The later Actions run also executes the invitation race on both
  engines.
- The opt-in concurrent invitation test now captures `core.security` audit
  records and asserts one successful completion, an active user with the
  submitted usable password, no pending invitation row, and exactly one
  `initial_password_setup_completed` audit record for that user.
- Before the Actions fallback, the local disposable database rerun failed:
  Docker could not create the PostgreSQL
  container, returning `mkdir
  /home/dockerd/.local/share/docker/vfs/dir/c92d05491a5bd4094c2b7f18bef7b7de18f120ce5799334349eab0422fa24972-init/usr/share/locale/zh_TW:
  no space left on device`. PostgreSQL and MariaDB concurrency tests were not
  run; MariaDB was not attempted after the PostgreSQL creation failure. The
  host overlay was 7.9 GB total and 99% used with about 83 MB free after
  cleanup. The previous migration/data/auth runs on PostgreSQL 16.16 and
  MariaDB 11.8.10 remain valid historical evidence; the Actions run below now
  verifies the concurrency assertions on both engines.
- Cleanup was limited to three unused anonymous volumes created by this task
  (`0a493c0253ee99981575372245bdf901e9bf302b8581987f6fda358800093739`,
  `7c792ac85ec7d61d73f4a0211e7d1d38afa2a4ebcd3c9c5bb7b3fe4d2fe1938c`,
  `79b3bfbddc5ad4825543296b9a966755437543f222bf04cacf847df5e458d927`),
  after confirming they had no container references. Docker volume count went
  from 31 to 28; the three existing images were preserved. The task-created
  clean-wheel venv and the current failed run's pytest temp directory were
  also removed. No production or unrelated database resources were used.
- Redis verification for this review: isolated `redis:7-alpine`, server
  `7.4.12`, bound to `127.0.0.1` with a test-only password and no persistent
  volume; `tests/test_redis_auth_flows.py` plus
  `tests/test_redis_integration.py`: **4 passed**. Container removed.
  The complete package suite with Redis enabled then passed **83 passed, 4
  skipped**; skips were two disposable DB and two artifact-enabled docs tests.
  An earlier full Redis attempt reached 80 passed, 1 skipped, 6 setup errors
  under `ENOSPC`; after removing only task-created installed-wheel targets
  and pytest scratch directories, the complete rerun passed. The ordinary
  full suite without Redis had passed 79 with 8 opt-in skips.
- Package controls are explicitly documented: disabling
  `AUTH_PUBLIC_REGISTRATION_ENABLED` hides package session and API
  registration routes. `AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` gates only
  the package session/browser resend form; the package has no API resend
  route, and the setting does not gate application-defined API routes. API
  and hybrid consumers must supply their route and policy, including network
  and normalized-email budgets, shared Redis in multi-worker deployments, and
  neutral responses that do not disclose account eligibility. `CONFIGURATION.md`,
  `README-HYBRID.md`, `README-API.md`, and `AI agent docs/AUTH-HYBRID.md` now
  say this directly; regression checks cover the documentation.
- DiD Official Website consumer report: the website team reports integrating
  the DID-DJCore 1.1.0 wheel built from
  `120eca098773acb2c0ad50beee839fe0b8a86b63` against a fresh disposable MySQL
  test database, with **61 passed, 0 skipped**, including migration 0003 and
  its MySQL-specific fresh-schema test. This is user-reported consumer
  evidence, not a package test run in this environment. It does not verify an
  existing-data website upgrade, package invitation concurrency, or
  production deployment.
- Current environment capacity and alternatives (rechecked 2026-12-13): the
  connected task runner has 79 MB free on its 7.9 GB `/` overlay. Docker
  29.9.2 uses `vfs`; the `postgres:16` and `mariadb:11` images are present but
  no containers are running. Local DB ports have no listeners and no database
  URL variables are configured. PostgreSQL container creation previously hit
  `no space left on device` with about 423 MB free, so no DB container was
  attempted with only 79 MB. No unrelated Docker images, volumes, or data were
  removed or modified.
- The accessible environment list has saved configurations named
  `did_djcore` and `did-official-website-v2` marked runnable, but they are
  saved configs rather than active runtimes. No start/select operation for
  those configurations is exposed in this task. This is the only connected
  local runner. Its Docker capacity remains insufficient; GitHub Actions is
  now the repeatable isolated runner. Results follow below.
- `did_djcore/guided_docs/HOSTING.md` records the exact per-engine test
  commands and prerequisites: fetch `origin/main`, install the API/dev test
  extras and matching DB driver, start a newly named container labeled
  `did-djcore.disposable=true` on a loopback-only port with test-only
  credentials, set the explicit disposable acknowledgement and local admin
  URL, then run the test with `-k postgres` or `-k mysql`. Each invocation
  performs the legacy consumer upgrade and the two-worker invitation race on
  one uniquely named database and drops only that database.
- Final 1.1.0 review build command:
  `.venv/bin/python -m build --no-isolation --sdist --wheel --outdir
  /tmp/did-djcore-1.1.0-runner-review-20261213`. The wheel and sdist are
  `did_djcore-1.1.0-py3-none-any.whl` and `did_djcore-1.1.0.tar.gz` in that
  directory. Both passed `twine check --strict`; the artifact-aware docs
  suite passed **11/11**; installed-wheel `pip check` reported no broken
  requirements. Wheel metadata reports `1.1.0`; inspection found 127 wheel
  entries and 186 sdist entries, including migration `0003`, auth templates,
  static files, API/session examples, and human/AI docs. No bytecode, cache,
  or SQLite artifacts were found. The installed wheel's API and session
  examples each passed `manage.py check`, `migrate --noinput`, and WSGI/ASGI
  imports. Exact artifact sizes and hashes are included in the draft PR and
  final review report; these artifacts remain local and unpublished.
- Provider deployment, provider Redis TLS/topology, mysqlclient production
  connectivity, cPanel runtime, WebSockets, and production database migration
  remain unverified. No external consumer or production database was contacted.
- The 1.0.0 release remains published and unchanged. This checkpoint does not
  create a 1.1.0 tag/release, merge PR #1, deploy, or publish to PyPI.

### GitHub Actions disposable database verification (2026-12-13)

- Repository Actions availability is confirmed by workflow run
  [49113878357](https://github.com/Dedicated-IT-Developers/did_djcore/actions/runs/49113878357)
  on commit `4386dc8fd4e6131c365627c1c43d57929e68ff17`. The public repository
  accepted the `pull_request` workflow and both jobs completed successfully.
  Connected-app access to repository/workflow policy endpoints returned 403,
  so policy settings could not be independently enumerated; the successful PR
  run demonstrates that this workflow is allowed to execute.
- PostgreSQL job: service image `postgres:16.16` reported server **16.16**;
  psycopg **3.3.9**. Command:
  `python -m pytest -q -rs tests/test_disposable_database_migration.py -k postgres`;
  result **1 passed, 1 deselected**.
- MariaDB job: service image `mariadb:11.8.10` reported server
  **11.8.10-MariaDB-ubu2404**; PyMySQL **1.2.4**. Command:
  `python -m pytest -q -rs tests/test_disposable_database_migration.py -k mysql`;
  result **1 passed, 1 deselected**.
- Each selected test starts from the legacy `origin/main` API sample, upgrades
  the same generated database with the current package, checks preserved user
  hash, migration records, package tables, and API login, then races two workers
  to consume a signed initial-password invitation. Assertions require exactly
  one successful attempt, an active user with the expected usable password,
  no remaining pending invitation, and exactly one matching success audit
  event. Each test drops only its UUID-named database in `finally`; GitHub
  Actions removed the two labeled ephemeral service containers at job end.
- The workflow uses `ubuntu-24.04`, exact PostgreSQL/MariaDB patch tags, pinned
  checkout/setup-python action commit SHAs, Python 3.12, and pinned DB drivers.
  It uses only ephemeral test credentials and generated service databases; no
  repository secrets or external database endpoints are configured.
- These results verify consumer upgrade and invitation concurrency on
  disposable PostgreSQL and MariaDB. They do not verify an existing production
  database upgrade, the production `mysqlclient` path (MariaDB used PyMySQL),
  provider hosting, production Redis TLS/topology, proxy behavior, storage ACLs,
  or WebSocket hosting. The DiD Official Website result remains separate,
  user-reported consumer evidence: **61 passed, 0 skipped** on a fresh
  disposable MySQL database using the wheel from `120eca0`; it did not exercise
  package invitation concurrency or an existing-data upgrade.

## Current verification (2026-12-03)

- Starting commit: `c0be48a7f53bc2239128fdca066d2a7ba7c030cc`.
- Local checkpoint: `87ab48dfe39a7530eb90ef26b21a8b76de1131c3` (`Migrate mailers and expose API retry timing`).
- Local checkpoint: `d3ccd4be462ab7b86dae264c609b29b8ac070893` (`Cover authentication and storage security flows`).
- Local checkpoint: `c785c8bea0357a28cf93cf6c4e6c7e7e8b35110e` (`Add hosting and upgrade guidance`).
- Local checkpoint: `ece83686f81a91d394797f2b6478b4583a2f3166` (`Verify Redis limiter integration`).
- Local checkpoint: `d6ea1d5c2a33bd788a9215bcaa484b25cb099b00` (`Harden auth defaults and test legacy hosting paths`).
- Local checkpoint: `cc676f29255e736c74cb038a5d2579ecbbe1ba9f` (`Test shared-network limits and consumer upgrades`).
- Local checkpoint: `137a662a94773acbc64215bcb2e8facde2bd7f7e` (`Add consumer API-key coverage and config authority`).
- Local checkpoint: `be49af2bb38915a28f0fc902156c3cb3ff8abd1e` (`Add classroom shared-network profile tests`).
- Local checkpoint: `12ab2ca6e4e54bc1fe4d671b7df5c5f14f058079` (`Add upgrade checklist and rotation coverage`).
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
- Security review: reduced package network login/register defaults to the documented `10/m` and `5/m` values (API `10/min` and `5/min`) and made inactive-account login responses indistinguishable from invalid credentials. Existing environment overrides still take precedence.
- Added `tests/test_legacy_migration.py`, which migrates a disposable SQLite database through the legacy package `0001` schema and current migrations, preserving existing package rows and adding the API-key table. It never connects to a production database.
- Added `tests/test_hosting_config.py`, which builds a disposable production settings configuration with explicit HTTPS, non-SQLite, fail-closed Redis, SMTP, and host values. Provider services are not contacted.
- Previous local verification: `.venv/bin/python -m pytest -q` passed 27 tests with 3 opt-in Redis skips; a fresh temporary Redis 7 container raised this to 30 passed. Ruff passed.
- Added 100-attempt shared-network request tests for session login/register and API login/register. The tests independently raise the other layer to confirm the package budgets (`10/m` login, `5/m` registration) and DRF budgets (`10/min` login, `5/min` registration); all 100 attempts use one source IP and distinct users/emails.
- Added a consumer-project upgrade test that archives `origin/main`, copies its API sample into a disposable project, migrates with the old package, creates a real password hash and user, then upgrades the same SQLite database with the current package. It verifies the password, authentication, migration records, API-key table, and current API login. No production database or external database service is used.
- Latest local verification: `.venv/bin/python -m pytest -q` passed 34 tests with 3 opt-in Redis skips; with a fresh temporary Redis 7 Alpine container it passed 37 tests. `.venv/bin/ruff check .` and `git diff --check` passed, with no secrets or generated artifacts found in the reviewed changes.
- Added consumer-level API-key tests for explicit scopes, missing scopes, expiry, revocation, inactive owners, one-time secret storage, and protected unscoped endpoints.
- Added `guided_docs/CONFIGURATION.md` as the authoritative settings/defaults reference and linked it from the human and AI-agent manuals. Added a regression test that compares its rate values to `config/defaults.py`; corrected the AI manual's stale statement about duplicate limiter calls.
- Latest verification after this checkpoint: `.venv/bin/python -m pytest -q` passed 40 tests with 3 opt-in Redis skips; a fresh temporary Redis 7 Alpine container passed 43 tests. Ruff and `git diff --check` passed. A wheel and sdist were built into `/tmp`, installed into an isolated target, and confirmed to include the authoritative configuration reference.
- Preserved the restrictive default profile and added an optional classroom profile: package login/register `120/m`, DRF API login/register `120/min`, identifier budgets unchanged at `20/m` and `5/h`, and Redis enabled/required. The 120-per-minute values provide 20% headroom over 100 one-request-per-user attempts in a fixed window; this is a tunable deployment profile, not a capacity guarantee.
- Fixed DRF throttle classes to read the current configured rate map when instantiated, so consumer/test overrides actually affect the effective throttle rather than an import-time snapshot.
- Added successful classroom-profile tests for 100 valid session logins, API logins, session registrations, and API registrations from separate shared IPs with package and DRF layers enabled together. Added real-Redis cross-IP identifier coverage.
- Latest verification after the classroom changes: `.venv/bin/python -m pytest -q` passed 41 tests with 4 opt-in Redis skips; a fresh temporary Redis 7 Alpine container passed 45 tests. Ruff and `git diff --check` passed. Wheel/sdist build and isolated installation passed, including the classroom env example and configuration reference.
- Added `DEVELOPMENT_CHECKLIST.md`, a requirement-by-requirement status table distinguishing locally tested behavior, deployment-dependent verification, and still-missing follow-up work.
- Added API-key rotation coverage: the old credential is rejected, the replacement works, and owner/scope/expiry continuity is checked.
- Re-ran final verification after the checklist and rotation changes: `.venv/bin/python -m pytest -q` passed 42 tests with 4 opt-in Redis skips; a fresh temporary Redis 7 Alpine container passed 46 tests. Ruff and `git diff --check` passed. Wheel/sdist build and isolated installation passed, confirming `api_keys.py`, `CONFIGURATION.md`, and the classroom env example are present.
- The real-Redis concurrency test initially crossed a fixed-minute boundary once during a full run; the concurrency assertions now use a one-hour fixed window to isolate atomicity from boundary rollover. Three isolated race reruns and the final full Redis suite passed.

Completed in this iteration:
- Added login and registration identifier budgets separate from network budgets to package session and API views.
- Hash package fixed-window limiter cache keys using Django salted_hmac.
- Namespaced session view budgets and API login/register network budgets.
- Trusted proxy middleware sets ASGI scope scheme after validating a trusted peer and protocol.
- Documented new knobs in START-HERE and changelog. Existing .env values override defaults.

Focused checks (Django 6.1.4, local memory cache, API sample): system check passed; 100 distinct invalid-credential login attempts from one IP returned 401; same identifier returned 20 x 401 then 429; raw target email absent in local memory cache keys. Trusted peer changed ASGI scheme to https and untrusted peer left it http.

Plan reconciliation and remaining implementation work:
- Authentication flows, inactive-account privacy, private-media path/object checks, trusted-proxy parsing, Redis limiter behavior, packaging, and local hosting configuration are implemented and covered by local tests. API-key scope/expiry/revocation behavior and the broader application-specific object-authorization matrix still need more consumer-project coverage.
- The package and DRF shared-network layers now have 100-attempt tests for both session and API login/register. Deployment owners still need to tune the documented profile for their actual NAT/carrier traffic and confirm endpoint-wide DRF rates in staging.
- Under the restrictive default profile (`AUTH_LOGIN_RATE=10/m`, `AUTH_REGISTER_RATE=5/m`, `AUTH_LOGIN_IDENTIFIER_RATE=20/m`, `AUTH_REGISTER_IDENTIFIER_RATE=5/h`, `API_LOGIN_RATE=10/min`, `API_REGISTER_RATE=5/min`), 100 distinct same-IP attempts were tested and correctly received 429 responses after the configured limits.
- Under the optional classroom profile (`AUTH_LOGIN_RATE=120/m`, `AUTH_REGISTER_RATE=120/m`, `AUTH_LOGIN_IDENTIFIER_RATE=20/m`, `AUTH_REGISTER_IDENTIFIER_RATE=5/h`, `API_LOGIN_RATE=120/min`, `API_REGISTER_RATE=120/min`, with required Redis), 100 distinct valid session/API logins and registrations all succeeded with package and DRF layers enabled together. The profile assumes one request per user, valid data, one fixed minute, shared Redis across workers, and 20% headroom. Higher network limits improve shared-IP throughput but increase the blast radius of automated guessing and registration floods; retain identifier limits and tune to deployment capacity.
- Same-identifier attempts remained limited across changing IPs on the ordinary backend and on a fresh isolated Redis 7 container.
- The old-package consumer upgrade is verified on disposable SQLite. MySQL/PostgreSQL compatibility and migration from an existing production database remain unverified because no disposable service was available.
- No disposable MySQL or PostgreSQL service, client binary, or local Docker image was available in this environment; no database image was pulled and no external database was contacted.
- The authoritative configuration reference, classroom example, hosting/security guidance, and upgrade checklist are now centralized and packaged where applicable. Long workflow manuals retain contextual repeated snippets; compare them against `CONFIGURATION.md` whenever defaults change.
- Provider deployments (cPanel, Render, Windows/IIS or equivalent), provider Redis TLS/authentication/topology, and deployment-specific proxy, storage, backup, CDN, filesystem/ACL, and CORS behavior remain unverified. No deployment, merge, or publication was performed.

## Capability coverage checkpoint (`adaeb1b0382bc90b945f39838740ad39313ffe09`)

This checkpoint implements and documents the reusable configuration and
security capabilities that can be verified without provider services.

- `DATABASE_URL` now supports SQLite, PostgreSQL, and MySQL URL forms. Explicit
  `DB_*` values take precedence over URL components; PostgreSQL `sslmode`,
  MySQL CA/cert/key/charset, and connect timeouts are mapped to Django
  `OPTIONS`. A SQLite `:memory:` regression test protects disposable tests.
- Redis configuration now exposes a key prefix, socket connect/read timeouts,
  and health-check interval. Unit tests cover the mapping and the isolated
  Redis suite covers actual limiter operation, cross-IP identifier limits,
  outage policy, and concurrency.
- Added configurable `Permissions-Policy`, `mark_private_response()` cache
  controls, upload body/field/file limits, exact production-host validation,
  session/CSRF lifetime controls, and legacy PBKDF2-SHA1 read compatibility.
  Tests cover these settings and private-response headers; callers still own
  object authorization.
- Private filesystem behavior remains package-owned and tested. S3-compatible
  object storage, PWA/service-worker/push, WebSocket protocol/authentication,
  and bucket/CDN/ACL behavior are intentionally consumer/deployment-owned.
- Human and AI-agent docs now point to packaged `CONFIGURATION.md` as the
  authoritative reference and separate Linux/Nginx, Windows/IIS, cPanel,
  Render, and Docker guidance. No separate portable skill package is included.
  API/session examples pass checks, migration checks, and WSGI/ASGI imports.

Verification after this checkpoint:

- `.venv/bin/python -m pytest -q`: **49 passed, 4 skipped** (the skips are
  opt-in Redis tests when no service URL is supplied).
- Temporary isolated Redis 7 Alpine container on `127.0.0.1:6385`:
  **53 passed**; the container was removed after the run. This is not a
  production Redis verification.
- `.venv/bin/ruff check .` and `git diff --check`: passed.
- API and session examples: `manage.py check`,
  `makemigrations --check --dry-run`, `migrate --check`, and WSGI/ASGI
  imports passed.
- `python -m build` produced wheel and sdist; an isolated `pip install
  --no-deps` of the wheel confirmed `CONFIGURATION.md`, `HOSTING.md`, the
  classroom environment example, both sample projects, and `auth/api_keys.py`.
- Disposable MySQL/PostgreSQL migration tests remain unavailable: no local
  service, Docker image, client binary, or Python driver was present. No
  production or external database was contacted.

The working tree was reviewed for secrets and generated artifacts before the
checkpoint. Only placeholder credentials/URLs in examples and test fixtures
are present. The branch remains unmerged; nothing was deployed or published.

Follow-up documentation checkpoint: `6fbd34cbc0f03d2e940f69c74753c6e588e08a4c`
(`Clarify upgrade checklist status classes`).

## Independent release/security review checkpoint (`0e52931f3c23e0943c40ea86cbafe6c831a300e3`)

An independent offline review was performed against `origin/main..13e497e`
and the approved plan. The managed Codex security-scan backend was not
available, so this review inspected every changed text file in the range and
traced the security-sensitive code into its tests and callers.

Confirmed findings fixed in this checkpoint:

- **Medium — identifier throttle normalization inconsistency.**
  `did_djcore/auth/rate_limit.py` used `lower()` for session identifier keys
  while API login/register/reset used `casefold()`. Unicode case variants
  could therefore receive separate session buckets. The helper now uses
  `strip().casefold()[:254]`; `tests/test_rate_limit.py` covers `Straße` →
  `strasse` normalization.
- **Medium — private cache helper allowed unsafe configuration.**
  `mark_private_response()` accepted values such as `public, max-age=60`,
  undermining the privacy contract of an authorized private response. The
  settings builder and runtime helper now reject `public` and require
  `private`, `no-store`, or `no-cache`. `tests/test_configuration_options.py`
  covers builder and runtime rejection while retaining configurable private
  values.

 Review evidence and current status:

- Authentication flows, JWT refresh/revocation, account-enumeration behavior,
  API-key scopes/expiry/revocation/rotation, restrictive/classroom limits,
  cross-IP identifier limits, Redis outage/concurrency, trusted proxy WSGI /
  ASGI parsing, private filesystem traversal/overlap/object-authorization
  boundaries, CSRF/secure defaults, legacy hashers, and package contents were
  reviewed against source and tests. No additional confirmed exploitable issue
  was found in the reviewed range.
- Full local suite after the fixes: **51 passed, 4 skipped**.
- Temporary isolated Redis 7 Alpine suite: **55 passed**, then the container
  was removed. Provider Redis TLS, authentication, and topology remain
  unverified.
- Ruff, diff checks, API/session example checks, migration checks, and WSGI /
  ASGI imports passed. Wheel/sdist build and isolated wheel installation passed;
  the installed package contains the authoritative configuration and hosting
  docs, AI security guide, classroom example, both sample projects, and API
  key module.
- No PostgreSQL/MySQL service, Docker image, client binary, listener, or Python
  driver was available. No disposable database migration test was run and no
  external or production database was contacted.
- The checklist now distinguishes locally tested capabilities, provider-
  dependent verification, and intentionally consumer-owned integrations.
  Object storage/presigned URL policy, PWA/WebSockets, process managers,
  web-server header sanitization, bucket/CDN/ACL behavior, and provider
  deployments remain application/provider responsibilities or unverified.
- Removed a pre-existing extra blank line at EOF in `tests/test_api_keys.py`
  so `git diff --check origin/main..HEAD` is clean. Final release-review
  checkpoint: `e8f9183e7c262f7d9aff048ad45e733ea0746d66`.

## Disposable database and cache-policy checkpoint (`81c6fb8bc268b1d76332cdf7c2f9fe9f00f4405c`)

- Added `tests/test_disposable_database_migration.py`, an opt-in integration
  test for PostgreSQL and MySQL/MariaDB. It requires both
  `DID_DJCORE_RUN_DB_INTEGRATION=1` and
  `DID_DJCORE_DISPOSABLE_DB_ACK=I-ACKNOWLEDGE-DISPOSABLE-DB`, rejects hosts
  other than localhost/127.0.0.1/::1, creates a unique database through an
  admin URL, runs the old-package API consumer and current package against
  that same database, verifies migration records, existing password hashes,
  users, package/API-key tables, authentication, and API login, then drops
  only its generated database in `finally`.
- No PostgreSQL/MariaDB/MySQL image, service, listener, or Python driver was
  available here. Both integration tests therefore skipped; no external or
  production database was contacted. `guided_docs/HOSTING.md` contains exact
  local Docker, driver-install, environment, and pytest commands for running
  each test against a disposable service.
- Private-response cache semantics are now explicit: `private, no-store`
  prevents storage; `private, max-age=N` permits only private-cache storage
  until expiry; `private, no-cache` permits private storage but requires
  revalidation before reuse. The builder and runtime helper reject `public`,
  `s-maxage`, and values lacking a private/no-store/no-cache directive.
  Regression tests cover public, shared, and missing-private directives.
- Verification after this checkpoint: `.venv/bin/python -m pytest -q` **53
  passed, 6 skipped**; `.venv/bin/ruff check .` and `git diff --check` passed;
  API/session example checks and WSGI/ASGI imports passed; wheel/sdist build
  and isolated wheel installation passed with the updated docs, examples,
  and test module packaged. The 6 skips are the 4 opt-in Redis tests plus the
  2 opt-in disposable database tests.
- Follow-up documentation checkpoint `3c22a912f372be4e12fe72d6af158ab06e53bb07`
  uses the repository `.venv/bin/python` in the reproducible driver-install
  commands.

## Current isolated-service verification (`b33c61351b6141f154e89372798520101c68d49b`)

- Reviewed `tests/test_disposable_database_migration.py` and `HOSTING.md`
  before execution. The tests now skip when the admin URL is absent, reject
  non-local hosts, require the explicit disposable acknowledgement, require a
  running Docker container labeled `did-djcore.disposable=true`, create a
  unique database name, and drop only that generated database in `finally`.
  The documented Docker commands use fresh named containers, non-default
  host ports, test-only credentials, and the required label.
- No PostgreSQL, MySQL, or MariaDB image was present; no corresponding Python
  driver (`psycopg`, `psycopg2`, `PyMySQL`, or `mysqlclient`) was installed;
  and no database listener was available. The two database integration tests
  were skipped. No existing localhost service was contacted or modified.
- Full current suite with a temporary isolated `redis:7-alpine` container on
  `127.0.0.1:6387`: **57 passed, 2 skipped**. Redis server version was
  **7.4.12**. The container was removed by the test cleanup trap.
- Ruff and diff checks passed. The wheel and sdist rebuilt successfully, and
  an isolated wheel install confirmed the authoritative docs, AI security
  guide, classroom example, API/session examples, and `auth/api_keys.py`.
- The PostgreSQL/MySQL/MariaDB migration capability remains implemented and
  opt-in but unverified here. The exact local Docker/driver commands remain in
  `guided_docs/HOSTING.md`.

## Fresh disposable database execution (`696be8b4ccb93784715c4d64800f75a0f0f51ef8`)

- Starting from `8b6ceaa`, pulled only the documented `postgres:16` and
  `mariadb:11` images. Installed `psycopg 3.3.9` with
  `psycopg-binary 3.3.9`, `PyMySQL 1.2.4`; `mysqlclient 2.3.2` was also
  attempted but could not build because `pkg-config` found none of
  `mysqlclient`, `mariadb`, `libmariadb`, or `perconaserverclient`.
- PostgreSQL run: fresh container ID beginning `56463499`, image
  `postgres:16`, label `did-djcore.disposable=true`, port `55432`, server
  **16.16**. Readiness passed with `pg_isready`; migration test result:
  **1 passed, 1 deselected**. The container was removed afterward.
- MariaDB run: fresh container ID beginning `2f9a5856`, image `mariadb:11`,
  label `did-djcore.disposable=true`, port `43306`, server **11.8.10**.
  Readiness used a TCP `SELECT 1` probe after `mariadb-admin ping` proved too
  early during one initial attempt; migration test result: **1 passed, 1
  deselected**. The container was removed afterward. A temporary
  `sitecustomize.py` installed PyMySQL as `MySQLdb` only inside the disposable
  consumer project; it was removed with the temp directory.
- The initial MariaDB attempt failed before database creation with PyMySQL
  `(2013, 'Lost connection to MySQL server during query')` because the
  documented ping probe did not guarantee TCP SQL readiness. It was not
  counted as a pass; the documented probe was strengthened and the fresh
  rerun passed.
- Final current-commit Redis run: fresh `redis:7-alpine`, server **7.4.12**,
  **57 passed, 2 skipped**; only the two database tests were skipped in that
  ordinary invocation because no integration URLs were set. The Redis
  container was removed afterward.
- Final wheel/sdist rebuild and isolated install passed, including inspection
  of the authoritative docs, examples, AI security guide, API-key module,
  and disposable test module. No existing localhost or production database
  was contacted or modified.

## Release-candidate preparation

- Selected version: **`1.0.0rc1`**, encoded in `pyproject.toml`; the packaged
  START-HERE and AI-agent index identify the same RC version.
- Production database-driver guidance is now explicit: PostgreSQL uses
  `psycopg`/`psycopg[binary]`; Django's MySQL/MariaDB backend uses
  `mysqlclient`/`MySQLdb`. PyMySQL is only the disposable-test compatibility
  shim. The package intentionally does not install database drivers.
- `mysqlclient 2.3.2` installation was attempted with the fresh MariaDB
  container available. It failed before installation because `pkg-config`
  could not find `mysqlclient`, `mariadb`, `libmariadb`, or
  `perconaserverclient`; no native client development libraries were present.
  Therefore the RC claim is MariaDB tested with PyMySQL shim, while the
  production `mysqlclient` path remains unverified.
- Final RC artifact checks passed: `python -m build` produced
  `did_djcore-1.0.0rc1-py3-none-any.whl` and
  `did_djcore-1.0.0rc1.tar.gz`; the wheel installed into a clean target and
  reported version `1.0.0rc1`, and the sdist contained the configuration docs
  and disposable test module. Provider deployments, provider Redis
  TLS/topology, production database migration, and deployment-specific
  proxy/storage/ACL behavior remain unverified.
- Final RC tests: API/session example checks and WSGI/ASGI imports passed;
  Ruff and PR-range diff checks passed; a fresh isolated `redis:7-alpine`
  server 7.4.12 run passed **57 tests with 2 database-test skips**.
- Release-candidate documentation/version checkpoint: `e240b8c633b8aa7ca17b2a56a62338eae110694f`.

## Documentation and AI-agent readiness checkpoint (`244ffcd`; recorded by the following handoff update)

- Audited the implementation, packaged documentation, examples, and current
  links rather than treating labels as authoritative. The root README now has
  one entry point at `did_djcore/guided_docs/START-HERE.md`, explains source
  versus installed version-matched docs, and gives reproducible package-path
  commands.
- Added the packaged `AI agent docs/AGENT-QUICK-REFERENCE.md` and
  `guided_docs/AGENTS.md` copyable template. The prompt-prefix file now routes
  to the actual package layout and identifies the predecessor
  `DJANGO-CORE-SETTINGS.md`/`docs/` names as historical only. The portable
  skill question was evaluated: no separate skill artifact is included because
  it would duplicate versioned authoritative docs; the quick reference and
  template are the portable repository artifacts.
- Rebuilt the configuration reference from the effective builder/defaults
  code, including database URL precedence/TLS options, Redis settings,
  security headers/cache controls, upload limits, session/CSRF behavior,
  authentication, email, and dev/production prerequisites. Reconciled the
  API/session examples with clean installation commands, protected endpoints,
  `.env.example` files, and local-versus-production Redis requirements.
- Added `tests/test_documentation.py`: local Markdown link and required-file
  checks, stale predecessor-path checks, configuration/default alignment,
  `DJANGO_BASE_DIR` `.env` discovery from outside the project root, and
  optional built wheel/sdist content inspection via `DID_DJCORE_DIST_DIR`.
- Documentation regression tests: **5 passed, 1 skipped**. The skip is the
  distribution-content assertion when no artifact directory is supplied; it
  is run as part of the release build below. Full suite and final artifact
  results are still pending for this checkpoint. No secrets or generated
  artifacts are intended for the commit.
- Final documentation checkpoint results: full suite **57 passed, 7 skipped**;
  `.venv/bin/ruff check .` and `git diff --check` passed. Both API-sample and
  SESSION-sample passed `manage.py check`,
  `makemigrations --check --dry-run`, and WSGI/ASGI imports with an isolated
  in-memory SQLite URL.
- Rebuilt `did_djcore-1.0.0rc1-py3-none-any.whl` and
  `did_djcore-1.0.0rc1.tar.gz`. With `DID_DJCORE_DIST_DIR=dist`, the
  documentation test passed **5 passed**; clean-target wheel installation
  reported version `1.0.0rc1` and found all six required packaged docs and
  examples. Direct wheel/sdist inspection found **121 wheel** and **179 sdist**
  entries, with no `.pyc`, `__pycache__`, or SQLite artifacts. A secret-pattern
  review found no credentials or private keys; only documented placeholders and
  local-only test passwords remain.

## Documentation discovery correction checkpoint (current working changes)

- Corrected `AI agent docs/AGENT-QUICK-REFERENCE.md` to use `../HOSTING.md`
  from its packaged subdirectory and to name the actual HOSTING sections for
  production release and disposable PostgreSQL/MySQL migration testing. It no
  longer refers to a nonexistent migration section in `START-HERE.md`.
- Corrected the authoritative configuration units: `AUTH_VERIFY_HOURS` is a
  24-hour activation window and `AUTH_RESET_SECONDS` is a 3600-second reset
  window. Other grouped table entries were reviewed against the builder and
  defaults; upload sizes are bytes, upload counts are counts, cookie/token
  lifetimes are seconds/days as named, and Redis/DB timeouts are seconds.
- Root README and the copyable `AGENTS.md` now discover installed docs using
  `importlib.util.find_spec` and `submodule_search_locations`, without
  importing `did_djcore` or building Django settings. `tests/test_documentation.py`
  removes production variables and verifies this against a clean wheel.
- Documentation checks now cover quick-reference relative paths and actual
  HOSTING migration references. With the rebuilt RC wheel/sdist, the focused
  documentation/configuration suite was **10 passed, 0 skipped**; the full
  suite was **60 passed, 8 skipped**. Ruff and diff checks passed. The 8 full-suite
  skips are the existing opt-in Redis/database tests plus the artifact checks
  when their environment variables are not supplied; artifact-enabled focused
  tests had no skips.
- Rebuilt `did_djcore-1.0.0rc1-py3-none-any.whl` and
  `did_djcore-1.0.0rc1.tar.gz`; direct inspection found 121 wheel and 179
  sdist entries, with no bytecode, cache-directory, or SQLite artifacts. No
  release was created and no PyPI publication occurred.

## Published RC1 verification and follow-up (`2026-12-04`)

- GitHub release `v1.0.0rc1` is a pre-release targeting
  `67af5124144cf089e4f41ecffa85a08476b1ec93`. PR #1 remains open and draft.
- PyPI metadata reports `did-djcore` version `1.0.0rc1`, `Requires-Python >=3.12`,
  and both expected files. Downloaded PyPI files and GitHub release assets are
  byte-identical: wheel size **173,015** and SHA-256
  `df5b115207b77d3ee88f50acf756585fdbdabe08267bc3b56a9ed329669a0884`; sdist
  size **151,209** and SHA-256
  `b00479648c95b816a7536d12eb5de5269a7998d1485cbfdb89b33f029ed2d2c8`.
- Archive inspection found the required package code, both migrations, auth
  templates, static files, API/session examples, `START-HERE.md`,
  `CONFIGURATION.md`, `HOSTING.md`, `AGENTS.md`, and AI-agent docs in both
  distributions. No bytecode, cache directories, or SQLite artifacts were
  present.
- A downloaded PyPI wheel installed into a clean target outside the checkout.
  With production variables absent, `importlib.util.find_spec` located and
  read `guided_docs/START-HERE.md` and `CONFIGURATION.md` without importing
  `did_djcore` or building Django settings.
- The published RC1 root README had relative links that are unsafe for PyPI
  rendering. The working tree now uses absolute links anchored to
  `v1.0.0rc1`, adds a regression test, and explains that stable links must be
  changed only after verifying a `v1.0.0` tag exists. Since PyPI/GitHub
  artifacts are immutable, this fix is not present in published RC1 and is a
  reason to recommend `1.0.0rc2` before stable release.
- New documentation/release checks: focused artifact-enabled suite **9
  passed, 0 skipped**; full suite **59 passed, 8 skipped**; Ruff, diff checks,
  and `twine check` passed. The 8 skips remain the opt-in Redis/database and
  artifact checks when their environment variables are not supplied; the
  artifact-enabled focused run had no skips.
- `pip check` passed. `pip-audit` reported no known vulnerabilities for the
  audited dependencies; it skipped the stale editable local package metadata
  (`did-djcore 1.0.0`) as not found on PyPI. A clean PyPI-wheel install,
  rather than that stale environment, verified the published package version.
- Python 3.12.14/Django 6.1.4 and the published `Requires-Python >=3.12` /
  Django `<6.2` range are locally represented, but Python 3.13+ patch levels,
  future Django releases, provider deployments, provider Redis TLS/topology,
  mysqlclient production connectivity, and migration from a real existing
  production database remain unverified.

## I See Queue consumer pilot evidence (`2026-12-04`, user-provided)

- The I See Queue consumer integrated RC1 locally with **93 tests passed and 5
  skipped**, excluding Daphne. Clean SQLite migrations passed and the legacy
  `django_project_core_settings` app label and migration graph were preserved.
  No confirmed DID-DJCore package defect was found in that pilot.
- The pilot did not verify MySQL/MariaDB, Redis, WebSockets, or cPanel runtime
  behavior. Daphne/asyncio hangs occurred on the consumer's Windows host in
  both old and new package environments, so this is not established as a
  DID-DJCore defect.
- The old and new `[redis]` extras both provide `django-redis`. The consumer
  explicitly declares `django-redis` and `channels-redis`; the package docs
  now state that `django-redis` serves Django cache/rate limiting and cannot
  replace a Channels channel-layer backend.

## Stable-release gate from RC1 review

- Current work remains based on `1.0.0rc1`; no stable version or tag was
  created. The root README's public links are anchored to `v1.0.0rc1` until a
  release manager verifies that `v1.0.0` exists, then updates the links in the
  same stable-release commit and reruns the PyPI README regression test.
- Recommendation: **NO-GO for stable `1.0.0`; publish `1.0.0rc2` first**.
  The reason is the immutable RC1 PyPI README link defect and its follow-up
  fix, not a confirmed package security or migration defect. Stable artifacts
  should be built only from the stable-version commit after the tag/link
  verification step.

## Final stable-release review (`2026-12-04`)

- The current source checks passed: full `pytest -q` **60 passed, 8 skipped**;
  artifact-enabled documentation/configuration tests **10 passed, 0 skipped**;
  Ruff, `git diff --check`, `twine check`, and `pip check` passed. The skipped
  tests are the existing opt-in Redis/database/provider checks when their
  services or explicit fixtures are not supplied.
- A fresh temporary RC1 wheel and sdist were built without changing `dist/`.
  The wheel is **173,483 bytes**, SHA-256
  `f359987215fb77b045fe128fb519c964482e9ecb3f07b4132d36dcc10b8acca1`; the
  sdist is **152,415 bytes**, SHA-256
  `d50a2a124f0a4e3cbf25cd976d2f13e8aa92c5fe20fb43b0df0a3edf030f095c`.
  `twine check` passed and both archives contain the required code,
  migrations, templates, static files, examples, human docs, and AI docs.
  These are local review artifacts, not published release files.
- The published RC1 artifacts remain the immutable byte-identical GitHub/PyPI
  files recorded above. The current source includes the README-link fix and
  Redis/Channels documentation, so publishing stable directly from RC1 would
  omit reviewed changes. **NO-GO for stable 1.0.0; RC2 is recommended first.**
- The user-provided I See Queue evidence remains positive for SQLite and
  migration compatibility (93 passed, 5 skipped, Daphne excluded), but does
  not verify MySQL/MariaDB, Redis, WebSockets, cPanel, or provider hosting.
  `mysqlclient` production connectivity, Python 3.13+, future Django versions,
  and real existing-database migration remain unverified.

## RC2 review preparation (`2026-12-04`)

- Starting point was commit `34d331e2fc916b1f3dfcdbf32ead3e5cd7f5cfa5` with a
  clean working tree. The package version, root README links, packaged guide
  title/index, checklist target, and release notes are now aligned to
  `1.0.0rc2`.
- RC2 links point to `v1.0.0rc2`, which is intentionally not claimed to exist
  yet. The release order is: review the final RC2 commit; create the tag at
  that exact commit; verify all GitHub documentation targets and the rendered
  PyPI README; then create the pre-release and upload only after review.
- Fresh RC2 build, clean installation, archive inspection, and final test
  results are recorded below. Published RC1 artifacts and the temporary RC1
  review artifacts were not reused.

### RC2 verification results

- Full `PYTHONPATH=. .venv/bin/python -m pytest -q`: **60 passed, 8 skipped**.
  Artifact-enabled documentation/configuration tests: **10 passed, 0
  skipped**. Ruff, `git diff --check`, and `pip check` passed. `pip-audit`
  reported no known vulnerabilities; it skipped only the stale editable local
  `did-djcore 1.0.0` metadata because that version is not on PyPI.
- Fresh artifacts are stored outside the repository at
  `/workspace/did_djcore-1.0.0rc2-final-release/` as
  `did_djcore-1.0.0rc2-py3-none-any.whl` and
  `did_djcore-1.0.0rc2.tar.gz`; `twine check` passed for both. The final
  artifact sizes and SHA-256 values are reported with the final commit below.
  The sdist embeds this handoff, so its digest must be taken from the exact
  final build rather than copied into the source archive itself.
- Archive inspection found 121 wheel and 179 sdist entries, including both
  migrations, API/session examples, human documentation, and AI-agent
  documentation. No `.pyc`, `__pycache__`, or SQLite artifacts were present.
- A clean target install with production variables and
  `DJANGO_SETTINGS_MODULE` absent reported version `1.0.0rc2`; `find_spec`
  located and read `START-HERE.md` and the AI index without importing
  `did_djcore` or building Django settings.
- The clean-install command was first retried after correcting a test-harness
  working-directory path; the successful rerun above is the result counted.
- No RC2 tag, GitHub release, or PyPI/TestPyPI upload was created. The RC2
  tag verification step remains pending review: create the tag at this exact
  final commit, verify all README URLs resolve under that tag and the PyPI
  rendering, then proceed with release publication only if those checks pass.

## Stable 1.0.0 review preparation (`2026-12-04`)

- RC2 is published and verified at `v1.0.0rc2`; no source changes exist after
  that tag. The stable preparation changes only the package version, stable
  documentation links, packaged guide version labels, and release-gate text.
- Stable links intentionally point to `v1.0.0` before that tag exists. The
  required order is: review the final stable commit; create `v1.0.0` at that
  exact commit; verify every README URL under the tag and on the rendered PyPI
  page; then publish the GitHub release and PyPI files. No stable tag or
  release is claimed yet.
- Stable review checks from the current preparation commit passed: full
  `pytest -q` **60 passed, 8 skipped**; artifact-enabled
  documentation/configuration checks **10 passed, 0 skipped**; Ruff,
  `git diff --check`, `pip check`, and `pip-audit` passed. The eight skips are
  the opt-in Redis/database/provider checks, and pip-audit skipped only the
  stale editable local package metadata because `did-djcore 1.0.0` is not on
  PyPI.
- A fresh stable wheel and sdist passed `twine check`. Archive inspection found
  121 wheel and 179 sdist entries, including both migrations, API/session
  examples, human documentation, and AI-agent documentation, with no
  bytecode, cache, or SQLite artifacts. A clean wheel install reported
  `1.0.0` and located/read the version-matched human and AI docs without
  importing `did_djcore` or configuring Django settings.
- These checks must be repeated for the final documentation checkpoint below;
  the final artifact paths and SHA-256 values are reported with that exact
  final commit. No stable tag, GitHub release, or PyPI upload exists.
