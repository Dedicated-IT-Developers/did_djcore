# Current checkpoint ? neutrality and documentation audit (2026-12-21)

Branch `feature/1.2.0-configuration-foundation`; baseline and `main` remain
`61f4e32a841bac297271beed9d8bdff6d8e3c1af`. Existing Phase 1?6 source and docs
are preserved and uncommitted. Published 1.1.0 artifacts are not modified.
Phases 1?6 have working-tree implementations; Phase 6 local check evidence is
below in its dated section. This file's older 1.0/1.1 review records are
chronological historical evidence, not current branch or release status.

Neutrality findings: removed the consumer-branded sample brand package description;
renamed/generalized the shipped sample LMS/sample product sample directory, DB identifier,
comments and production origins to `example_app`/`example.com`; updated its
index. `NOTICE` upstream attribution, DID-DJCore package/import identity, GitHub
repository links, and named Phase 7 targets/historical reports remain. Those
names are required for package identity, legal attribution or exact compatibility
planning/evidence and are not package defaults or sample identities. No consumer
project was modified. Current source and fresh wheel/sdist contain no matches for
consumer-specific brand/domain terms. Whole-repository exceptions: this handoff
and checklist preserve exact names in historical reports and prior integration
plans; old ignored `.qa-artifacts-installed` and `.qa-artifacts-phase5` snapshots
include older copied artifacts with consumer-specific sample names. Other ignored QA
snapshots were not rewritten. Fresh
candidate artifacts exclude local handoff/checklist and have a zero-hit scan.
Package GitHub owner/repository links are package identity, and `NOTICE` retains
required upstream attribution. No source setting/API/environment name changed.

Added the bundled feature inventory distinguishing released 1.1.0 from unreleased
1.2.0 and planned Phase 7. Final docs checks: 14 passed. Working-tree suite:
237 passed, 21 skipped. Final unpacked final-sdist suite: 236 passed, 22 skipped (the extra skip is the
Git-history upgrade rehearsal, intentionally unavailable in an sdist). Final artifact
documentation checks: 14 passed, including installed-wheel docs discovery. All
skipped cases are optional Redis or PostgreSQL/MySQL tests. Django
check, makemigrations consistency, Ruff, pip check, diff check, fresh wheel/sdist,
strict Twine, clean wheel documentation discovery and archive scan passed.
Dedicated Phase 6 Redis could not be reached via Windows loopback and WSL launch
returned E_ACCESSDENIED; do not stop PID 17931 without access and fresh identity
confirmation. No cleanup attempted. Current candidate PostgreSQL/MySQL tests and consumer pilots remain unverified. The
whole-workspace audit is therefore not a ?zero matches? result: named historical
reports and old ignored QA snapshots are preserved. Current source samples and fresh
distributions are neutral. No source behavior/API/env name was renamed.

# DID-DJCore upgrade checkpoint

> Historical checkpoint from 2026-12-13: Phase 5 review status. Superseded by the
> current 2026-12-21 neutrality/documentation checkpoint above; do not use this
> block as the current phase, branch, or release status.

Historical status (2026-12-13): stable `1.0.0` was published on 2026-12-07. The current `work` branch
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
- a consumer website consumer report: the website team reports integrating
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
  `did_djcore` and `consumer-b-project` marked runnable, but they are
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
  or WebSocket hosting. The a consumer website result remains separate,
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

## Phase 1 configuration foundation (unreleased)

Baseline remains 61f4e32a841bac297271beed9d8bdff6d8e3c1af. Work is on
feature/1.2.0-configuration-foundation; no tags, release artifacts or consumers
were modified. Metadata/dependencies/migrations are unchanged.

Added effective-settings diagnostics and an explicit validate_settings API.
Blank production secrets and malformed invitation rates fail at construction;
legacy weak non-empty secrets warn in checks. Effective insecure overrides fail
Django checks or explicit validation rather than being silently rewritten.
Errors for boolean/integer, database port/timeout and origin/CSP input no longer
include their raw values. See bundled FOUNDATION.md for compatibility impacts.

Root AGENTS.md and docs/MAINTAINERS.md route maintainers; installed START-HERE.md
routes consumers. ROADMAP.md separates existing invitations, rate windows and
logging capabilities from future work. No health endpoint exists in the package;
prior audit references to health examples were not evidence of a packaged API.

Verification uses .venv-phase1 and disposable SQLite/build/install directories.
The initial install needed network permission after WinError 10013. The local
branch creation needed Git write permission after cannot-lock-ref failure.
No production credentials or consumer databases were used.

### Phase 1 verification results (2026-12-19)

- Python 3.14.3; Django 6.1.4 in disposable .venv-phase1.
- Full suite with DID_DJCORE_DIST_DIR and DID_DJCORE_WHEEL_PATH enabled:
  102 passed, 6 skipped in 51.01s.
- Skipped: four Redis integration cases (no DID_DJCORE_REDIS_URL), two disposable
  database cases (no explicit RUN_DB_INTEGRATION/acknowledgement). No live services used.
- Django check --settings=tests.settings: no issues.
- makemigrations --check --dry-run: no changes detected.
- Ruff across did_djcore/tests: all checks passed. git diff --check: passed.
- Wheel/sdist build --no-isolation: exit 0; Twine checks passed. Required bundled
  documentation and clean wheel installation tests passed, including FOUNDATION.md.
- check --deploy against tests.settings: expected non-production failure:
  mail.E001 (console backend), security.W004/W008/W009/W012/W016. This is NOT
  production deployment certification. Repeat against disposable production-shaped
  consumers with real drivers/services before release.
- main and v1.1.0 peeled commit remain the original baseline. No commit/push,
  tag, merge, publish, consumer upgrade, dependency or migration edits performed.
- Local build artifacts retain 1.1.0 metadata solely for verification; never
  upload these as published 1.1.0 replacements. Authorized release work must set
  the new version and update version-scoped documentation together.

Next recommended phase: registration/completion extension contracts, then
cross-surface lifecycle enforcement; follow ROADMAP.md. Phase 1 is not 1.2.0
release readiness. Review explicit validation adoption and weak-secret rotation
before consumers upgrade; production check errors now expose unsafe overrides.

## Phase 2 completed for review (2026-12-19, unreleased)

Work remains uncommitted on feature/1.2.0-configuration-foundation, including all
Phase 1 edits. main and peeled v1.1.0 remain at
61f4e32a841bac297271beed9d8bdff6d8e3c1af. No consumers, dependencies, migration
files, package version, published artifacts, tags or remote branches were changed.

### Delivered and reviewed

- RegistrationFields: shared service validation, HTML prefixed fields and API
  registration_fields object; explicit scalar user_fields and transactional
  save_profile. Protected privilege/identity fields rejected. DB uniqueness
  conflicts roll back and return generic errors. Unknown application authority
  fields remain the consumer's responsibility; database constraints are required.
- PasswordCompletion: immutable credential-free event with ID, user ID, operation
  and database. Ordered transactional handlers and ordered best-effort post-commit
  notifications for change/reset/setup. Handler failures are redacted; session
  and API failures tested; setup failure restores invitation state for retry.
- Opt-in email_or_username: compatible model required, ambiguous OR matches denied,
  inactive accounts denied, default email behavior retained. Package forms/API and
  backend reject fallback backend composition before login. Arbitrary consumer
  authentication entry points remain responsible for honoring system checks.
- Review fixes: HTML extension constructors no longer receive raw POST/passwords;
  enabled extensions reject non-default user/pending write routing before writes;
  JSON extension data must be an object; invalid hook lists/imports are checked;
  logging-handler failure cannot abort later post-commit callbacks. Profile code
  must use default DB; cross-database transactions are not supported.
- Invalid profile/proxy/CSP parser errors redact raw inputs. Original minimal
  settings import remains valid. Builder checks are automatic on import; Django
  effective-settings checks require running check; validate_settings is explicit
  and supplements rather than replaces system checks.
- AUTH-EXTENSIONS.md, configuration/session/API/hybrid and AI guides, example
  module, maintainer guidance, roadmap and checklist describe actual contracts.

### Fresh verification of current Phase 2 code

Environment: existing isolated .venv-phase1, Python 3.14.3, Django 6.1.4.
- Focused extensions + existing auth regression: 63 passed before final backend-order
  cases; final focused extension run: 39 passed in 10.67s.
- Full suite with DID_DJCORE_DIST_DIR and DID_DJCORE_WHEEL_PATH pointing to freshly
  built .qa-artifacts-phase2: 141 passed, 6 skipped in 62.17s.
- Django check --settings=tests.settings: no issues (0 silenced).
- makemigrations --check --dry-run --settings=tests.settings: no changes detected.
- Ruff did_djcore/tests: all checks passed. git diff --check passed.
- Wheel and sdist build --no-isolation: exit 0. Twine: both PASSED.
- Clean wheel install and required bundled-documentation tests enabled and passed.
  Archive comparison confirms current extensions.py, AUTH-EXTENSIONS.md and example
  bytes match wheel; sdist contains extensions; no bytecode, DB or .env in wheel.
- Username tests use a fresh subprocess, auth.User and an in-memory SQLite schema.
  This avoids falsely swapping the active suite user model. Main tests are disposable.

### Unverified external-service/release gates

Four Redis tests skipped: no DID_DJCORE_REDIS_URL. Two disposable PostgreSQL/MySQL
cases skipped: no configured acknowledged disposable containers/databases.
Docker CLI is installed, but both normal and elevated read-only checks failed;
elevated error: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the
file specified. No daemon, production service or consumer database was started or
contacted. Real database concurrency, provider TLS/proxies, production deployment,
consumer A and consumer B pilots remain unverified. SQLite unique-constraint
and rollback tests are not proof of PostgreSQL/MySQL race behavior.

Phase 2 implementation is complete and ready for review, not 1.2.0 release-ready.
Next authorized phase should address explicit multi-minute durations and optional
first-attempt windows with old fixed-window defaults retained. No Phase 3 code
was started. Forced password enforcement, broader revocation, durable notification
outbox, database audit logging and performance optimization remain roadmap work.
Local verification artifacts still carry baseline metadata and must NEVER replace
published 1.1.0 artifacts. Versioning/publishing require separate authorization.

## Phase 3 rate limiting - complete for review (2026-12-19)

### Repository safety

Branch: feature/1.2.0-configuration-foundation. Existing uncommitted Phase 1/2
changes remain in place. main and peeled v1.1.0 still resolve to published baseline
61f4e32a841bac297271beed9d8bdff6d8e3c1af. No consumer, dependency, package-version,
migration, published-artifact or Git-history changes. Nothing staged, committed,
merged, tagged, pushed or published. Verification builds live only in ignored
.qa-artifacts-phase3 and MUST NOT replace published 1.1.0 artifacts.

### Implemented contracts and decisions

- Package parse_rate now accepts count/[duration]s|m|h|d, e.g. 5/10m or 100/30s.
  Count 1..2147483647, duration 1s..365d, maximum input length 128. Errors redact
  values. parse_api_rate adapts explicit durations plus legacy DRF first-letter
  periods; stock/third-party DRF parsing is not changed.
- CORE_RATE_LIMIT_WINDOW_MODE=fixed|first_attempt selects package counters on
  both session and API endpoints. API_RATE_LIMIT_WINDOW_MODE=sliding|first_attempt
  independently selects DID-DJCore DRF throttles. Defaults fixed/sliding retained.
  Public consume(key, rate, *, mode=None) supports an explicit per-call algorithm.
- First-attempt counters use one atomic primary Redis EVAL, millisecond expiry,
  saturating counters and rounded-up Retry-After. Denials do not extend TTL.
  Missing expiry, corrupt counter, backend error or unsupported backend fail closed
  by default; production never honors a fail-open override. No database writes.
- Default fixed keys and timeout are unchanged. First-attempt uses a separate
  rate-qualified HMAC namespace; changing mode/rate starts fresh budgets.
- DRF histories now use HMAC keys instead of raw IP/user/API-key identifiers.
  This intentional privacy fix resets existing DRF budgets once at upgrade/rollback;
  coordinate worker rollouts and keep package/edge controls enabled. Sliding DRF
  histories retain non-atomic updates; only first-attempt mode has the new strict
  atomic accounting. DRF cache outages now have safe Retry-After state.
- First-attempt requires django-redis RedisCache/DefaultClient and exceptions
  enabled. Builder validates effective rates/modes after overrides; Django checks
  and validate_settings cover later assignments (core.E027/E028/E029). No startup
  network requests or per-request environment parsing. Legacy fixed consumers do
  not load optional Redis modules. No speculative parser cache was introduced.
- Existing route topology, disabled-registration behavior, token/replay checks,
  session and JWT flows remain. Guide maps uncovered session activation/reset-
  confirmation routes and hybrid/alias budgets explicitly; use edge protection.

### Files and documentation

Runtime: auth/rate_limit.py, auth/throttling.py, config/defaults.py,
config/validation.py and settings/builder.py (paths relative to did_djcore).
Tests: new test_rate_extensions.py and benchmark_rate_limit.py; extended
real Redis integration/auth-flow and documentation tests; Phase 1's invalid-rate
fixture now uses 5/0m because 5/10m is deliberately valid.
Guidance: new bundled RATE-LIMITING.md; configuration, session/API/hybrid, hosting,
consumer AGENTS/AI guides and START-HERE updated. Maintainer architecture/testing,
ROADMAP.md and DEVELOPMENT_CHECKLIST.md updated. Guide includes school and public
website profiles, rate grammar/bounds, cache operations, outage/override behavior,
upgrade impacts and operational guarantees/limitations.

### Actual fresh verification

Environment: existing .venv-phase1, Python 3.14.3, Django 6.1.4, Windows host.
Docker daemon remains unavailable (dockerDesktopLinuxEngine named pipe missing).
Ubuntu WSL has Redis 7.0.15: started our own loopback-only port 16389 process,
persistence disabled (save empty, appendonly no), one DB and noeviction. Never
used a consumer/shared Redis. Persistence options were checked on that process. After all tests and final
benchmarks, PID 15101 was verified and shut down with NOSAVE; no temporary Redis
service remains running.

- Focused local rate/auth/config tests: 111 passed, 10 skipped before enabling Redis.
- First real-Redis run: 10 passed. Expanded multi-process/transport run: 15 passed
  in 21.20s. Four malformed-counter cases added and covered by the final full run.
- Final full suite with fresh artifact paths AND disposable Redis enabled:
  **212 passed, 2 skipped in 90.41s**. No Redis cases skipped. Covers 32-thread
  contention and four separate processes admitting exactly 5 attempts, stable TTL,
  expiry, malformed/missing-expiry state, failure policies, session registration,
  login/JWT/profile, shared-IP limits and identifiers across IPs.
- The two skips are disposable PostgreSQL/MySQL migration integration tests:
  Docker-backed labeled containers and explicit DB opt-in/ack were unavailable.
  SQLite test databases are disposable and do not prove those database engines.
- Django check --settings=tests.settings: no issues (0 silenced).
- makemigrations --check --dry-run --settings=tests.settings: no changes detected.
- Ruff did_djcore/tests: all checks passed. git diff --check passed (CRLF notices).
- Wheel and sdist build --no-isolation: exit 0. Twine: both PASSED.
  Final rebuild after documentation/test updates also exited 0; artifact/document
  rerun: 12 passed in 17.43s, both Twine checks and git diff --check passed again.
- Clean-target wheel installs, installed rate-runtime smoke test, optional Redis
  import isolation and bundled documentation checks passed in the full suite.
  These reuse dependencies from the isolated verification environment, not a fresh
  external package-index resolution. Wheel/sdist bytes match seven key current
  source/doc files; wheel contains no bytecode, database or .env files.
- An initial added transport test used nonexistent /api/auth/me/; corrected to the
  actual /api/auth/profile/ route, then reran successfully. The old Phase 1 test
  expecting 5/10m rejection was updated to an actually invalid zero duration.

Reproduction: build into .qa-artifacts-phase3; set DID_DJCORE_DIST_DIR and
DID_DJCORE_WHEEL_PATH to those fresh artifacts, and DID_DJCORE_REDIS_URL to a NEW
acknowledged disposable Redis server; run python -m pytest -q -rs. Real Redis
integration tests clear that cache, so never reuse a shared/production URL.

### Measurements (not production request benchmarks)

python -m tests.benchmark_rate_limit: five repeats, parser 100000 calls/repeat,
LocMem 10000, Redis 1000. Windows Python client -> Ubuntu WSL loopback Redis 7.0.15,
one sequential client, warm connection; normal running desktop, no CPU isolation.

| Operation | Median per call | Five sample values (microseconds) |
|---|---:|---|
| Legacy parser before change | 1.935 us | 1.935, 1.699, 2.609, 2.458, 1.737 |
| Legacy parser after change | 1.302 us | 2.434, 1.245, 1.159, 2.360, 1.302 |
| Explicit duration parser | 1.706 us | 2.389, 2.000, 1.218, 1.162, 1.706 |
| DRF legacy adapter | 2.722 us | 2.907, 2.722, 1.673, 3.887, 1.843 |
| LocMem fixed before | 94.948 us | 103.814, 94.948, 84.130, 76.565, 105.207 |
| LocMem fixed after | 66.453 us | 53.318, 80.288, 69.507, 64.628, 66.453 |
| Redis fixed after | 3150.457 us | 3327.225, 3150.457, 3119.032, 2837.533, 3174.412 |
| Redis first-attempt | 1896.837 us | 1663.026, 1896.837, 1820.635, 1941.132, 2068.279 |

Ranges overlap on parser/LocMem samples; no general optimization claim. Fixed uses
cache add then incr for an existing window; first-attempt uses one EVAL instead,
with TTL included. No extra round trip for expiry; initial fixed add also uses one.
DRF sliding accepts use get+set. Connection setup/health checks/retries can add
operations. These are per-budget measurements, not end-to-end request latency,
throughput, p95/p99, memory or production capacity evidence. Three budgets are
normally checked on API login. These final samples include the malformed-counter guard and were measured after
the full test run; the earlier exploratory run had different timings, reinforcing
that these desktop microbenchmarks are not stable production guarantees.

### Compatibility / remaining release gates

Ordinary 1.1.0 rate formats/defaults retained. Previously unbounded/nonstandard
rates outside the documented new bounds now fail startup; migrate to bounded
ASCII formats before upgrading. DRF namespace reset is intentional and documented.
New first-attempt keys are also reset by secret/prefix changes or rate/mode changes.
Guarantees assume shared consistent primary configuration with no key eviction;
restart/data loss/asynchronous failover can reset budgets. Sentinel/sharded/custom
clients and provider ACL/TLS/failover behavior are not certified. No live provider
or production deployment was tested.

Phase 3 is implemented and ready for review, NOT a release-ready 1.2.0 package.
Still required: disposable MySQL/PostgreSQL integration, consumer A and a consumer organization
Website v2 pilots, production-shaped proxy/TLS/Redis deployment review and broader
performance baselines. Next phase: design forced-password restrictions across
sessions/API/hybrid together with deactivation and credential/session revocation.
Database audit logging and broader performance work remain later phases.

## Phase 4 lifecycle - complete for review (2026-12-20)

### Design / audit

Existing password-aware Django sessions/JWT access/package refresh checks already
reject changed encoded passwords on the next credential lookup. Ordinary password
changes do not revoke API keys; is_active alone is reversible and can revive old
credentials if toggled back. Existing invitation tokens carried purpose/UID only.
The implemented service uses password replacement with a NEW unusable value as
an irreversible credential boundary, plus APIKey.revoked_at and pending deletion.
No new package-owned state or migrations are required. Consumer-owned restriction
state is an explicitly configured non-null Boolean user field; never auto-added.

### Implemented APIs / files

New auth/lifecycle.py: PasswordLifecycleMiddleware, clear_password_restriction,
revoke_credentials(user=..., deactivate=False), deactivate_account(user=...),
reactivate_account(user=...). New auth/lifecycle_authentication.py provides
LifecycleJWTAuthentication and CSRF-preserving LifecycleSessionAuthentication.
All services are trusted server-side APIs: consumers authorize operators/targets.
Revocation invalidates the PASSWORD as well as existing sessions/JWTs; recovery
with a new password is mandatory. It is not password-preserving logout-all.

Builder environment settings: CORE_ACCOUNT_LIFECYCLE_ENABLED=false and
CORE_PASSWORD_CHANGE_FIELD=empty. Opt-in installs middleware/JWT class. The field
requires explicit transactional clear_password_restriction callback registration.
checks.py adds E030-E035. restrictions validate the dedicated Boolean at runtime;
JWT lifecycle access/refresh enforce active/password checks even if JWT flags are
misconfigured. Custom per-view authenticators still require consumer integration.

services.py locks current users for password changes/reset/activation when enabled;
stale authenticated password changes are rejected. api_keys.py serializes issuance
and rotation on user-before-key locks; revocation only updates target-owned keys.
API key authentication denies restricted accounts. tokens.py binds enabled-mode
activation/setup links to the current password-derived session hash; cancelled
links cannot become valid on re-invitation. Old unbound links require reissue.
extensions.py prevents public registration assignment of the lifecycle field.

Documentation: bundled LIFECYCLE.md and examples/lifecycle.py; configuration,
session/API/hybrid, AUTH-EXTENSIONS, entry points, consumer AGENTS/AI guides,
maintainer guide, roadmap and checklist updated. No Phase 5 work started.

### Guarantees / costs / compatibility

Defaults remain opt-out; existing registration, identity mode, hooks and rate limits
are preserved. No package migration, dependency/version or consumer pin changes.
Revocation becomes effective after commit at the next credential check, not for
in-flight authenticated requests. Existing 1.1.0 password-claim JWTs are covered;
external signature-only/stateless JWT validators are NOT immediately revoked.
Supported session/JWT authentication already reads the user; no new lifecycle table
lookup/write per request. API keys retain their previous last_used_at write.
Requires default DB primary-consistent reads/writes and ordinary Django password
session hashes. Restriction enforcement returns 403 (no redirect loop); recovery
uses fixed package URL names. Custom authentication/URL overrides must be reviewed.
Simply setting is_active=False is not the revocation service. Do not restore old
password hashes or un-revoke API-key rows. Ordinary successful password operations
leave API keys valid unless explicitly revoked. New invitations remain preferred.

Enabled invitation format intentionally rejects old links. Coordinate worker rollout
and reissue them. Disabling lifecycle removes restrictions and binding checks; do
not downgrade mid-recovery or before old link lifetimes/pending state are reviewed.
Reactivate returns an active unusable-password user; use package password-reset
service (stock Django reset forms may exclude unusable passwords), or leave inactive
and issue a new initial setup invitation. Authorization/business rules remain consumer-owned.

### Fresh verification and repaired interruption

The interrupted test fixture used schema_editor.add_field on the sample AbstractUser;
SQLite table reconstruction reintroduced inherited username/M2M columns. Replaced
with a test-only ADD/DROP of the disposable Boolean column; metadata restored on
teardown. No working consumer database/schema was touched. Also fixed the test's
Ruff semicolon violation. Interrupted migration check finished: no changes detected.

- Initial default auth regression: 67 passed.
- Repaired lifecycle suite: 7 passed; expanded focused lifecycle/auth/invitation/API-key
  suite: 82 passed in 25.48s. Added two final builder/password-claim tests afterwards.
- Final full suite WITH fresh phase4 artifacts and disposable Redis:
  **225 passed, 2 skipped in 100.62s**. Includes 13 lifecycle tests, default
  regressions, real Redis tests, installed-wheel and bundled-documentation checks.
- Django check: no issues (0 silenced); makemigrations --check --dry-run: no changes.
- Ruff: all checks passed. git diff --check passed (README CRLF notice only).
- Fresh wheel/sdist build --no-isolation exit 0. Both Twine checks PASSED.
- Eight Phase 4 runtime/doc files byte-matched wheel and sdist; no wheel bytecode,
  database or .env. Clean-target installation uses existing isolated dependencies,
  not a newly resolved dependency matrix.

Environment: .venv-phase1, Python 3.14.3, Django 6.1.4. Real Redis 7.0.15 in Ubuntu
WSL on dedicated loopback port 16390, PID 16974; persistence disabled/noeviction.
Docker elevated availability check failed: dockerDesktopLinuxEngine pipe missing.
Two skipped cases are opt-in disposable PostgreSQL/MySQL migrations; no labeled
containers/DB acknowledgement configured. Real database concurrency is UNVERIFIED;
SQLite tests establish rollback and sequential stale-state handling only. No live
provider, external JWT service, consumer upgrade or production DB was exercised.

### Remaining gates / resume

Keep branch feature/1.2.0-configuration-foundation; main/v1.1.0 baseline remains
61f4e32a841bac297271beed9d8bdff6d8e3c1af. Preserve all uncommitted Phase 1-4 files.
Verification builds are .qa-artifacts-phase4, NOT published 1.1.0 replacements.
Reproduce full checks with fresh artifact env paths and a NEW disposable Redis URL.
Real Redis tests clear that cache. No staging/commit/push/merge/tag/publication.

Before release: PostgreSQL/MySQL lock contention and upgrade tests, disposable consumer A
and consumer B pilots, custom authentication-route review and provider
TLS/proxy/Redis checks. Phase 4 is ready for review, not 1.2.0 release readiness.
Recommended next phase is Phase 5 observability/redaction/correlation IDs and external
sinks, with DB audit retention/access/failure policy designed separately.


### Final Phase 4 closure

Final rebuild after the custom-route assertion: exit 0. Lifecycle + documentation
artifact rerun: 25 passed in 22.73s; both final Twine checks passed. Ruff/diff passed.
Redis PID 16974 was checked, shut down with NOSAVE, and its WSL process exited 0.
No temporary Redis service remains. Main and peeled v1.1.0 still equal the published
baseline; pyproject.toml and package migrations have no diff. All work remains
uncommitted on the feature branch. No consumer files, pins or databases changed.

Additional archive inspection found tests/lifecycle_urls.py is not included by the
existing sdist manifest. The full suite was run from the repository, not an unpacked
sdist. Installed package runtime and consumer docs are verified; standalone sdist
test-suite reproducibility is not claimed. Include test helpers/settings in a future
packaging verification pass if running the entire suite from sdist is required.


## Phase 5 logging/observability resume checkpoint (2026-12-20)

All Phase 1-4 edits preserved on feature/1.2.0-configuration-foundation. No version,
migration, consumer, published-artifact or Git-history change. Phase 5 implementation:
optional JSON console, private single-process rotation, trusted-peer sync/async
request IDs/CORS exposure, bounded recursive audit redaction, best-effort sink
failure, on-commit completion/account/key events, session login events and optional
rate outcomes. New guide: guided_docs/LOGGING.md. Existing console defaults retained.
No database audit table or health endpoints: no concrete requirement justifies costs.

Initial focused run: 107 passed. Expanded run caught a TEST fixture error: assigning
an incomplete LOGGING dictionary invoked Django's logging reconfiguration. Fixture
now temporarily disables LOGGING_CONFIG before assigning the diagnostic-only mapping;
no production behavior changed for that failure. Current verification is in progress.
Reactivation recovery and reissued invitation replay tests added; custom routes,
JWT/refresh, session/hybrid, hooks/rollback remain under targeted tests.

New files: observability.py, tests/test_observability.py,
tests/benchmark_observability.py, guided_docs/LOGGING.md. Updated auth audit/services/
views/API-key/lifecycle/model methods, builder/checks/http CORS, manifest/docs tests,
consumer-upgrade test's explicit no-Git skip, consumer/AI/maintainer documentation.
Manifest includes test helpers/settings and maintainer docs; standalone sdist suite
must be verified. No Git archive, database, bytecode or local environment belongs in
an artifact. Git-history upgrade test deliberately skips outside a checkout.

Microbenchmark (Python3.14.3, Django6.1.4, Windows11; 5x10,000 iterations): medians
response-only 12.835 us, response+correlation 23.858 us (+11.023us), JSON audit 47.932 us.
No DB/Redis operations added by logging or IDs; no per-request environment reads.
Measurements exclude disk/network delivery, real middleware/auth/SQL and production
percentiles. Disabled correlation installs no middleware; no parsing cache introduced.

A disposable Redis test service was started in an isolated WSL environment,
appendonly=no, maxmemory-policy=noeviction. Only this dedicated service may be cleared
by tests. Stop after verifying its PID with shutdown NOSAVE. Docker elevated info
failed: dockerDesktopLinuxEngine pipe missing. PostgreSQL/MySQL migration/concurrency
checks remain unverified, never infer SQLite proves lock contention safety.

Remaining commands: focused + full pytest with fresh .qa-artifacts-phase5 wheel/sdist
and DID_DJCORE_REDIS_URL=redis://127.0.0.1:16391/0; Django check/makemigrations dry-run,
Ruff/diff; build --no-isolation --outdir .qa-artifacts-phase5; Twine; clean-target
installation/docs; extract sdist safely and run its suite with this isolated Python.
Then record actual results here, update checklist, inspect refs/package migrations,
stop Redis and report Phase 5 review status. Do not start Phase 6 or publish.


## Final Phase 5 verification (2026-12-20)

Phase 5 implementation is complete for review, NOT full 1.2.0 release readiness.
The checkpoint above describes the interrupted-run resume instructions; this final
section supersedes its remaining-command list. No confirmed Phase 4 defect was
found in targeted review: reactivated unusable-password accounts recover through
the package reset service, and reissued setup invitations remain one-time. Added
coverage for these, JWT/refresh invalidation, custom route restrictions, rollback.

### Actual verification

- Final focused auth/lifecycle/observability: **111 passed in 20.41s**.
- Full checkout suite with fresh wheel/sdist + dedicated real Redis:
  **252 passed, 2 skipped in 88.65s**.
- Full unpacked-sdist suite: **251 passed, 3 skipped in 67.18s**. Confirmed
  did_djcore.__file__ points to extracted source, not the checkout. Two skips are
  disposable PostgreSQL/MySQL migration cases; the extra skip is the Git-history
  consumer upgrade rehearsal (sdist intentionally excludes .git). That rehearsal
  passed in the checkout run. The sdist includes tests/settings.py,
  tests/lifecycle_urls.py, tests/username_consumer.py and all Python tests.
- Django check: no issues (0 silenced). makemigrations --check --dry-run: no changes.
- Ruff and git diff --check passed (existing README line-ending notice only).
- Build --no-isolation returned 0; wheel/sdist Twine checks PASSED. Installed-wheel
  runtime (rates + correlation/JSON), clean-target installation, bundled guide
  discovery and archive helper/content tests passed as part of the full suite.
  Installation used isolated existing dependencies, not a newly resolved matrix.
- Artifact checks reject bytecode, databases, .env, caches and local environments;
  wheel excludes tests while sdist includes them. Runtime/LOGGING guide byte-match
  the source. Final documentation/manifest-only rebuild follows these tests.

### Compatibility/security and performance

Defaults retain text console, JSON security console, logger levels and stderr
streams. New opt-ins: CORE_LOG_FORMAT=json, CORE_REQUEST_ID_ENABLED,
CORE_RATE_LIMIT_LOG_EVENTS, CORE_LOG_FILE with bounded rotation values. File and
correlation disabled by default. No environment reads, DB queries or Redis
operations added per request by observability; file I/O only when enabled.
Public components: audit.audit / audit.JSONAuditFormatter and
observability.RequestIDMiddleware / observability.CorrelationFilter. ContextVar,
configuration helpers, on-commit scheduling and rate_event remain internal.

Review log-ingestion compatibility: raw incoming IDs no longer appear in audit;
nested sensitive fields/objects/collections are redacted, query strings omitted;
JSON drops arbitrary free-form messages/tracebacks in favor of application_log.
Existing text/third-party logging is NOT a universal sanitizer. Consumers own
custom token URL shapes and safe extra fields. New session login/account/key events
add INFO volume. Success events wait for commit and disappear on outer rollback.
Audit sink failures are best effort, never a security transaction rollback. No
mandatory durable delivery, retry, DB audit storage or health probes were added.

Trusted-peer IDs require upstream replacement of client headers and original socket
REMOTE_ADDR at the outer middleware. core.E036/E037 flag later unsafe middleware
order/public file-root overrides. Log paths must remain private; real ACLs/disk/full
collector failures require hosting validation. RotatingFileHandler is single-process
only. Use container streams/external collection for multiple workers. Streaming
iteration/background jobs/custom authentication integrations are consumer-owned.

Benchmark rerun after final formatter hardening (same 5x10,000 method): baseline
15.816 us, response+ID 18.076 us, JSON 37.433 us. Earlier samples were 12.835/23.858/47.932 us;
the variation precludes a stable production delta or optimization claim. Additional
5x1000 audit-call medians: 165.630 us with a formatting-only handler, 298.460 us with
local UTF-8 RotatingFileHandler (1 MiB/1 backup, private ignored benchmark log). Both
included safe metadata, INFO logging and formatting; no network. These were Windows
local measurements during test activity, not p95/p99, ASGI throughput, realistic
session/JWT request cost or external exporter latency. Phase 6 should establish
repeatable application-shaped baselines before optimization.

### Changed-file inventory and remaining release gates

New: did_djcore/observability.py, guided_docs/LOGGING.md,
tests/test_observability.py and tests/benchmark_observability.py.
Modified: auth/audit.py, services.py, views.py, api_keys.py, lifecycle.py,
rate_limit.py, throttling.py; models.py methods only; http.py CORS; settings/builder.py;
checks.py; .env.example; MANIFEST.in; tests/test_lifecycle.py,
test_documentation.py, test_consumer_upgrade.py; maintainer/consumer/AI guides,
ROADMAP, checklist and this handoff. All pre-existing Phase 1-4 work remains.

Main and peeled v1.1.0 equal 61f4e32a841bac297271beed9d8bdff6d8e3c1af.
No dependency/version/migration/consumer changes, commit/push/merge/tag/publication.
Verification artifacts stay in ignored .qa-artifacts-phase5, never published dist.
PostgreSQL/MySQL real concurrency and migration tests remain PENDING: Docker engine
pipe unavailable even outside sandbox. SQLite does not prove DB lock safety.
Also pending: supported dependency/OS matrix, disposable consumer A/DiD Website pilots,
provider proxy/ACL/collector/retention review and authorized release preparation.
Recommended next scope: Phase 6 application-shaped startup/memory/query/cache and
request-latency benchmarks, with evidence-based optimization only. Not started.


### Final artifact/cleanup closure

Final documentation/manifest-only rebuild returned 0; wheel and sdist Twine passed.
All 134 packaged source/doc files byte-matched the working source. The FINAL sdist
rerun passed **251 tests, 3 skipped in 65.10s**, including clean wheel installation
and bundled-doc checks. Skip reasons unchanged: two unavailable external DB tests
and one intentionally checkout-only Git-history rehearsal. This supersedes the
first sdist timing above; no test/code failures remain in available environments.

The isolated disposable Redis process was verified and shut down without saving, and the WSL process
exited 0. No test Redis service remains. The local benchmark log and verification
builds remain ignored under .qa-artifacts-phase5; no published artifacts replaced.
Ruff/diff checks and unchanged main/v1.1.0/version/migration checks passed. Phase 5
is ready for review with the external-service/release gates above, not for release.


## Phase 6 resume checkpoint (2026-12-20, verification in progress)

Preserved all Phase 1-5 changes, expected branch and baseline. Added benchmark-only
files tests/benchmark_applications.py, performance_settings.py, performance_urls.py,
test_performance_contract.py; bundled PERFORMANCE.md and disposable consumer plan.
No runtime/dependency/migration/version changes or consumer access. Two focused query/
percentile tests passed. Real Argon2 retained. No optimization retained without benefit.

Dedicated Redis 7.0.15 WSL port16392 PID17931, persistence disabled/noeviction, remains
running for measurements. Stop only after confirming that PID. Docker elevated info
again fails: dockerDesktopLinuxEngine pipe missing; DB tests remain pending.

Harness repairs: Django6.1 MAILERS cannot coexist with EMAIL_BACKEND; removed legacy
assignment in benchmark settings. Fixed Windows HANDLE ctypes signature. API keys
require explicit enable and a scoped consumer endpoint, not package profile route.
Production builder intentionally rejects SQLite; harness supplies synthetic unused
PostgreSQL config then explicitly overrides to marked disposable SQLite before setup.
These were harness issues, not reasons to relax package controls.

Run python -m tests.benchmark_applications with DID_DJCORE_REDIS_URL dedicated above;
output .qa-artifacts-phase6/applications.json is checkpointed after each fresh worker.
Three repetitions x dev/prod-shaped x session/API/hybrid, real hashing, new temp DBs.
No final performance/completion claim until all18 rows exist. Remaining: aggregate
results; full tests/checks/build/Twine/installed docs/unpacked-sdist; final notes and
Redis teardown. Consumer plan docs/CONSUMER-INTEGRATION-PLAN.md is NOT executed.


## Phase 6 verification closure (2026-12-21)

All 18 benchmark rows (dev/prod-shaped x session/API/hybrid x3) were present;
no benchmark rerun. Focused performance contract: 2 passed. Final full suite with
DID_DJCORE_REDIS_URL dedicated PID17931 and fresh built-artifact paths: **254 passed,
2 skipped in 114.90s**. Both skips are explicit disposable PostgreSQL/MySQL integrations;
Docker engine pipe unavailable. No SQLite substitution is claimed for DB correctness.

Django check clean; makemigrations --check --dry-run no changes; Ruff passed;
pip check found no broken requirements; git diff --check passed (README line-ending
notice only). Fresh isolated wheel/sdist build returned 0; strict Twine passed both.
Artifact inspection confirms wheel excludes tests and includes packaged performance
docs, sdist includes performance settings/urls/tests; clean installed-wheel docs and
runtime checks passed in the artifact-enabled suite. Session/API/hybrid examples were
measured by the dedicated harness, not installed as separate external consumer apps.
The full sdist suite was NOT run during this final turn; previous Phase5 sdist result
predates Phase6 files. Run it before release. No consumer integration, database-driver
matrix or real PostgreSQL/MySQL performance measurement was performed.

Benchmark data remains .qa-artifacts-phase6/applications.json: 18/18. Approximate
median startup package import 1.7-2.1s, Django setup 0.9-1.6s, working set 65.7-91.7MiB;
anonymous 0.8-1.6ms, session 4.5-6.9ms, JWT profile 4.4-8.8ms. Sample SQL budgets:
anonymous0, session2 reads, JWT1 read, API key2 queries including last_used write.
Argon2-backed password/service composites roughly140-210ms. Synthetic in-process small
samples, SQLite and platform timing are not production capacity/tail guarantees.
No runtime optimization retained; account freshness, hashing, API-key timestamp and
security controls unchanged. No dependencies/migrations/version changes.

Redis stop was requested only after PID17931/save-disabled/AOF-disabled identity check;
shutdown command did not return in this host call. Verify port16392 is no longer
accepting connections before claiming cleanup. If still up, retry NOSAVE only after
confirming PID17931. No other service or data cleanup authorized.

Phase 6 is complete for available local checks only. Remaining blockers: PostgreSQL/
MySQL integration and concurrency, full final sdist test, disposable consumer A/a consumer organization
Website v2 pilots, real production server/multiworker performance and host log/proxy
review. Next separate Phase 7: execute consumer integration plan on disposable copies;
do not change real consumer pins or databases.


## Phase 7 local review checkpoint (2026-12-21; incomplete)

### Preserved state and candidate

- Branch remains `feature/1.2.0-configuration-foundation`; `HEAD` is the published
  baseline `61f4e32a841bac297271beed9d8bdff6d8e3c1af`, and peeled `v1.1.0` is unchanged.
- Package `pyproject.toml` source version remains 1.1.0. No commit, tag, push, merge,
  consumer pin change or publication was made.
- A test-only candidate `1.2.0rc0+phase7.local` wheel/sdist was built under ignored
  `.qa-artifacts-phase7/candidate-dist` from a working-tree copy. It is distinct from
  the published package and must not be distributed as a release. Current files have
  not yet been rebuilt after the latest documentation/test adjustment.
- Sanitized consumer copies are under `.qa-artifacts-phase7/consumer-copies/{consumer A,website}`.
  They excluded `.git`, real `.env`, venv, DB, media and backups. The only source
  template copied later was the tracked Website `.env.production.example` and it was
  used only by its validation test. Real consumer checkout status was not changed.

### Evidence actually obtained

- Website candidate: used its existing Python/Django environment read-only, with the
  wheel site on `PYTHONPATH` and synthetic per-process settings. `manage.py check`
  passed; migrations applied to fresh disposable SQLite at `.qa-artifacts-phase7/db/website.sqlite3`;
  `manage.py test config.tests` passed 8/8. This does not test existing-data upgrade,
  real production DB, or a paired 1.1.0 baseline.
- consumer A candidate: settings required explicit consumer-specific `AUTH_DEFAULT_ROLE=student`
  and then reached MySQL backend checks. A process at configured 3306 rejected dummy
  credentials. Its identity/disposability was not confirmed, so no consumer A migration,
  test, or further connection was attempted. Full pilot is blocked.
- Current package suite: 233 passed, 25 skipped in 54.33 s. A preceding run was
  232 passed, 25 skipped, 1 failed: the 100-request API registration burst straddled a
  wall-clock fixed-minute boundary (5 allowed before boundary, 5 after). Updated only
  test parameters from minute to hour; package limits/defaults were not changed. The
  suite now passes. Run the suite again after artifact/doc finalization if code changes.
- Ruff passed; `pip check` clean; `git diff --check` passed (line-ending notices only).
  Earlier final-candidate artifact state passed strict Twine and import/version check,
  but repeat fresh wheel/sdist, archive scan, installed-doc discovery and extracted
  sdist suite after final updates.
- Redis: no dedicated Phase 7 test instance was established. Do not use an unrelated
  service. Docker engine unavailable. Windows PostgreSQL services existing on host do
  not qualify as disposable. Do not claim PostgreSQL/MySQL or Redis verified.
- No safe CI workflow was available for an unpushed working-tree candidate.

### Resume instructions / exact remaining work

1. Recheck branch/status, original consumer checkouts and source `pyproject.toml`.
2. Rebuild candidate copy as `1.2.0rc0+phase7.local` in isolated QA output (do not
   change source version); run strict Twine and inspect contents plus consumer-name scan.
3. Run source suite, Django check, migrations, Ruff, pip check and diff check; run
   clean-install docs tests and full test suite from extracted sdist.
4. Finish per integration plan with explicitly disposable paired v1.1.0/candidate
   copies, database and Redis. MySQL at 3306 was not proven disposable; never retry
   with guessed credentials or touch it. Obtain a safe service/CI authorization first.
5. If services remain unavailable, preserve Phase 7 as incomplete, list Website’s
   SQLite-only result and consumer A/service skips, and do not assert release readiness.

The rate test-only adjustment is at `tests/test_auth_flows.py`; the pilot status and
feature inventory are in `docs/CONSUMER-INTEGRATION-PLAN.md`, `ROADMAP.md`,
`DEVELOPMENT_CHECKLIST.md` and `did_djcore/guided_docs/FEATURE-INVENTORY.md`.

### Final candidate artifact verification update (2026-12-21)

The prior “not yet rebuilt” note is superseded. Final artifacts were rebuilt after
the documentation and test changes, and strict Twine plus `tests/test_documentation.py`
passed (14 passed). The archive scan found 0 consumer-name hits in the final wheel or
sdist; consumer A/B are generic in current packaged docs. Clean wheel target install
verified metadata `1.2.0rc0+phase7.local` and 11 expected guided docs. Full suite from
the exact extracted sdist passed **236, 22 skipped, 0 failed in 62.60s**. Source suite
passed **233, 25 skipped, 0 failed in 54.33s**. Django check clean; migration check
reported no changes; Ruff, pip check and `git diff --check` passed (Git printed only
line-ending notices). Fresh isolated build was blocked by sandbox network while
creating a PEP 517 env, then succeeded using already installed build dependencies with
`--no-isolation`; no packages were downloaded or changed.

Final local artifact SHA256 (for test evidence only): tag-built 1.1.0 wheel
`537296AD6C42CE5111E1F1B496CF5C6D9F29535299F88EAEDFEACBB92CE15354`; candidate wheel
`D23B6FDA41744D971EA6FD6093CA948CC47312BF15E4ABF3F17BC8FF8553EB4A`; candidate sdist
`B42FC841460753B54CEA045B68FDA933BA6B2684E0E8D4E1A947B6A8048632BC`. Source
`pyproject.toml` still says 1.1.0. `HEAD`, `main`, and peeled `v1.1.0` all remain at
the published baseline. Read-only status checks show both real consumer checkouts
unchanged from their pre-task statuses. These artifact checks do not close the missing
disposable DB/Redis or consumer paired-test gates; Phase 7 remains incomplete.

Service identity check after pilot: loopback 6379 is owned by `wslrelay` PID 2864,
not confirmed as an isolated disposable Redis instance; port 16392 is closed. Port
3306 is an existing unidentified MySQL listener,
running since 2026-12-14; it is not the isolated QA DB and was not used after its
synthetic-credential rejection. PostgreSQL 17/18 Windows services and port 5432 are
present, but no disposable cluster/database credentials or isolation were confirmed.
None of these services were stopped or used for migrations. Do not clean up or connect
to them without separate identity/isolation confirmation.

CI follow-up: `.github/workflows/disposable-db-integration.yml` already has labelled
PostgreSQL and MariaDB service-container jobs on pull requests to `main`. A Redis 7.4.2
labelled service job was added to run `tests/test_redis_integration.py` and
`tests/test_redis_auth_flows.py` with the workflow-provided mapped port. YAML parsing
could not be run locally because no YAML parser/actionlint/Ruby is installed. The
workflow has not run for this local candidate: it is unpushed and this task did not
create a PR or invoke external CI. Treat all three service checks as pending until an
authorized PR workflow completes successfully.

Paired follow-up: the 1.1.0 comparison wheel was rebuilt from `git archive v1.1.0`
(the tag resolves to the baseline above), installed into its own target, and identified
at runtime as 1.1.0. The final candidate wheel runtime metadata identified as
`1.2.0rc0+phase7.local`; both installed packages discovered `guided_docs/START-HERE.md`.
In the same sanitized Consumer B copy/environment, each artifact separately passed
`manage.py check`, fresh SQLite `migrate`, and `manage.py test config.tests` (8/8).
For synthetic existing-data rehearsal, the tag-built 1.1.0 migrated a separate SQLite
DB and created an application user plus package pending-setup and API-key rows with
synthetic data. Candidate migration returned “No migrations to apply”; candidate
runtime assertions confirmed all three persisted with their role/verification/setup/
scope/hash values. This verifies only that SQLite rehearsal, not MySQL/PostgreSQL or
real consumer data. The Website routes exercised here are session-focused; no complete
JWT/hybrid, authorization/revocation, logging/redaction/correlation or performance
comparison was completed. Consumer A remains blocked at unverified MySQL.

### Phase 7 continuation: disposable-service guards and final local artifact (2026-12-21)

Working state remains on `feature/1.2.0-configuration-foundation`; `HEAD`, `main`, and peeled `v1.1.0` are still `61f4e32a841bac297271beed9d8bdff6d8e3c1af`. Source `pyproject.toml` remains 1.1.0. No commit, push, PR, tag, merge, release, consumer edit, database migration or service shutdown occurred.

Added `tests/disposable_services.py` and `tests/test_disposable_service_guards.py`. Destructive DB/cache integrations now require a loopback URL with explicit port, Docker inspection of the named service, `did-djcore.disposable=true`, and the URL port published by that same container. DB integration validates both admin and target URLs. Redis fixtures validate before any `cache.clear()`. CI passes the Redis service container ID. This makes tests refuse URLs targeting an existing local service.

Verification after those changes:

- Focused guard/database/Redis command: **7 passed, 21 skipped**. Nineteen Redis cases skipped because `DID_DJCORE_REDIS_URL` was absent; two DB cases skipped because explicit integration acknowledgement/service configuration was absent.
- Full source suite from this working state: **240 passed, 25 skipped** (previous run in this continuation); exact freshly extracted sdist suite: **243 passed, 22 skipped in 57.50s**. Both skipped service integrations; SQLite does not substitute.
- Documentation/artifact tests against fresh candidate: **14 passed**. Strict Twine passed. Ruff and `pip check` passed. `git diff --check` passed with only CRLF notices.
- Fresh exact sdist includes `tests/disposable_services.py` and `tests/test_disposable_service_guards.py`; wheel has 79 guided-doc files, sdist 79; archive scan: zero hits for named consumers/brands. Candidate metadata is `1.2.0rc0+phase7.local`.
- Latest local-only candidate SHA256: wheel `A0C1F0AC6BACA23BDF04F0902F285E368B3B3B7A25795AFD1300ED00AF3FB37D`; sdist `089C2C73205A3A80CC1C3DD81CB0EED6F6CC08392392F965C12710AFDAD89985`. These are QA evidence artifacts under ignored `.qa-artifacts-phase7/candidate-dist`, not a published release.

Workflow `.github/workflows/disposable-db-integration.yml` was inspected. It is PR-only, has `contents: read` only, pins checkout/setup-python actions by SHA, disables checkout credential persistence, uses no GitHub secrets, and declares separately labelled PostgreSQL 16.16, MariaDB 11.8.10 and Redis 7.4.2 service containers with test-only credentials. The runner uses mapped loopback ports and passes each service container ID to the guard. No `actionlint`, YAML parser, or Docker daemon is available locally. Workflow syntax is visually reviewed, not parser-validated; no service job ran because no PR/push was authorized. Exact CI still required: run the workflow on this feature branch in an authorized PR; pass PostgreSQL and MariaDB disposable migration/concurrency tests plus Redis concurrency/auth-flow tests; archive successful job logs. No permission beyond read-only contents is currently needed.

Consumer pilots remain partial: Consumer B paired session-focused SQLite checks passed 8/8 for each package; synthetic user/setup/API-key rows survived an SQLite 1.1.0-to-candidate migration. This is not PostgreSQL/MySQL existing-data evidence or a JWT/hybrid/authorization/revocation/logging/rate/performance matrix. Consumer A is blocked at an unverified MySQL responder. No local database/Redis service was connected to or stopped; do not repeat probes against identified host services.

Next: do not claim release readiness. If CI requires remote state, request authorization before push/PR. Exact proposed branch is `feature/1.2.0-configuration-foundation`; proposed contents are complete Phase 1 through 7 source/docs/tests plus the read-only disposable-services workflow and guards. The code is committed and pushed; the paired Consumer A/B auth/security matrix still requires disposable services. Consumers remain pinned to published 1.1.0.

### GitHub CI verification and draft PR (2026-12-21)

Authorized development commit: `6c3f491b792237f7079e6bb342e2c9b6829cc2bc`
(`Add 1.2.0 configuration and auth foundations`). Pushed without force to
`origin/feature/1.2.0-configuration-foundation`. Draft PR #2 targets `main`:
https://github.com/Dedicated-IT-Developers/did_djcore/pull/2 . It remains draft and
unmerged. Remote `main` and peeled `v1.1.0` remain at
`61f4e32a841bac297271beed9d8bdff6d8e3c1af`.

PR workflow runs 4 (`50800131977`) and 5 (`50802902598`) both completed successfully for all jobs:

- PostgreSQL 16.16: **1 passed, 1 deselected** (the MariaDB-parameterized case).
- MariaDB 11.8.10: **1 passed, 1 deselected** (the PostgreSQL-parameterized case).
- Redis 7.4.2: **19 passed** (Redis integration and authentication-flow tests).

The three disposable service containers initialized and were stopped by Actions. The
successful run also confirms GitHub parsed and executed the workflow YAML. MariaDB
logged an `io_uring` permission warning and fell back to `libaio`; the test job passed.
No repository secrets were used. Local service limitations and consumer pilot gaps
remain as documented above: this CI validates the disposable package DB/Redis tests,
not consumer A/B application compatibility or production data.

This CI result is for the code commit above. A follow-up documentation-only commit records the run evidence; the tested code and workflow are unchanged. Do not merge, mark ready, tag or release; consumer auth/security/performance pilots remain incomplete.

### Phase 7 paired consumer pilot update (2026-12-21)

Repeated the website pilot in fresh sanitized copies under ignored
`.qa-artifacts-phase7/consumer-pilot-repeat` using the existing consumer Python
runtime read-only and separate installed-wheel overlays. For each copy, no `.env`,
production database, media or Git metadata was present/copied; each was forced to a
separate explicit SQLite path under the QA folder.

- Published wheel identity: 1.1.0; candidate identity: `1.2.0rc0+phase7.local`.
  For both: Django check clean, fresh SQLite migration passed, and the consumer's
  `config.tests` passed **8/8**.
- Existing-data rehearsal: baseline 1.1.0 DB was seeded with a synthetic user, role and
  email-verification state, a real Django password hash, pending password-setup row,
  and API-key hash/scopes. Candidate `migrate` returned **No migrations to apply**;
  candidate assertions confirmed each value/hash and password still valid.
- No consumer app performance claim: these sequential `manage.py test` durations are
  not controlled workloads and do not provide paired latency/throughput evidence.
- Consumer A settings require MySQL. There is no dedicated disposable MySQL instance
  available for this consumer pilot. Existing host MySQL/PostgreSQL/Redis services
  remain untouched; Consumer A app checks, migration and tests are blocked on an
  explicitly isolated MySQL service.
- Session/JWT/hybrid and auth extension/lifecycle behaviors have package-level neutral
  tests; PR run 5 passed package PostgreSQL (1 passed, 1 other-backend case deselected),
  MariaDB (1 passed, 1 other-backend case deselected) and Redis (19 passed). Do not
  describe these as full consumer application coverage. Roles/ownership, app invitation
  and forced-change behavior, consumer Redis limits, log/proxy correlation, and
  controlled paired performance remain open.

Phase 7 remains incomplete. PR #2 stays draft. No consumer settings, dependencies,
repositories, deployments or actual databases were modified. No release readiness or
upgrade authorization is implied.

### Phase 7 full website suite evidence (2026-12-21)

In addition to the existing `config.tests` 8/8 pair, ran the full website test suite
from each fresh sanitized copy with the published 1.1.0 overlay and candidate overlay.
Each copy had its own explicit SQLite DB and the same synthetic one-pixel
`media/default-user.jpg` at the path expected by the consumer's test. No `.env`, real
media, actual DB, or source repository was changed.

- 1.1.0: Django check clean; fresh migration passed; full suite **83 passed, 1 skipped
  (84 total)**.
- Candidate: Django check clean; fresh migration passed; full suite **83 passed, 1
  skipped (84 total)**.
- The single skip under each is the existing MySQL-only schema assertion, expected on
  SQLite. The initial baseline full-suite attempt without the synthetic media fixture
  failed only `test_profile_photo_fallback_uses_an_existing_local_media_file`; once the
  identical synthetic file was supplied to both sanitized copies, both complete suites
  passed. This was fixture omission from sanitization, not a package defect.
- Candidate full suite exercised website session login, registration, invitation,
  activation, password recovery, and permission tests. Test output showed setup/reset
  capability URL segments redacted. It did not verify actual reverse-proxy request ID
  propagation or consumer-specific Redis rate limits.
- No paired performance result is claimed: suite durations were sequential and not
  controlled benchmarks. Consumer A's settings hard-require MySQL and its consumer
  pilot remains blocked absent a dedicated disposable service. Package PG/MariaDB/
  Redis CI remains distinct from consumer-level evidence.

No confirmed package defect was found; no code or workflow change was necessary.
Phase 7 remains incomplete pending the MySQL consumer pilot and remaining consumer
security/performance matrix.

### Latest local candidate artifacts after pilot documentation update (2026-12-21)

Rebuilt the local-only `1.2.0rc0+phase7.local` wheel and sdist after updating the
consumer pilot evidence. Strict Twine passed; `tests/test_documentation.py` passed
14/14 against the fresh archives; both archives contain 79 guided-doc files and the
consumer-name scan reports zero hits. Latest SHA256 values supersede earlier local
candidate hashes in this handoff:

- Wheel: `0FA0B1CA4CE5D26614B182A5F2C76B799BBF0B99B181A2323E2D90AF8F44F45D`
- Sdist: `7302B05688452503E4DB7E2C5863CE0989A91B1B3B9C767D02BD7FD948E9A058`

Only documentation changed since the previous full exact-sdist suite run; source and
tests are unchanged. Do not infer a fresh full-suite run from this package-doc check.

### Latest PR-head CI status after paired-pilot evidence (2026-12-21)

Feature head at this check: `c8a085b4e065c72ec38975b223d264fbabbff7b6` on
`feature/1.2.0-configuration-foundation`; PR #2 remains draft and open. GitHub Actions
run 6 (`50816118107`) completed successfully:

- PostgreSQL 16.16: **1 passed, 1 deselected** (other DB backend).
- MariaDB 11.8.10: **1 passed, 1 deselected** (other DB backend).
- Redis 7.4.2: **19 passed**.

This run is on the paired-pilot evidence commit; no package source or workflow changed
in that commit. The PR description now includes run 6 and the latest candidate artifact
hashes. Local consumer pilot limitations and no-release assessment remain unchanged.

### LRMS disposable MySQL pilot blocker (2026-12-21)

Rechecked only the container runtime, without probing database hosts or ports. The
working tree was clean on `feature/1.2.0-configuration-foundation` at
`8cf55f80b614378fc225d185086191d58661d497`; the published `v1.1.0` tag peels to
`61f4e32a841bac297271beed9d8bdff6d8e3c1af`. Docker CLI is present, but `docker version`
could not connect because `//./pipe/docker_engine` does not exist. No disposable
MySQL service is available. The known Laragon service and all other existing local
services remain untouched; do not probe or use them.

To resume Consumer A safely, the operator must either start an isolated Docker Desktop
daemon and make it available to this workspace, or provision a dedicated disposable
MySQL container/service and provide its loopback-only host/port, database name, and
short-lived test credentials through local environment variables (not chat, source,
PR, or repository secrets). Use a fresh synthetic schema, never a working database.
The service must be identifiable as disposable and must not reuse an existing Laragon
container, schema, volume, or credentials. Confirm the exact MySQL version against
the sanitized consumer's supported configuration before starting it. Only after
identity is confirmed, create separate fresh and existing-data synthetic databases,
then rerun paired 1.1.0/candidate checks, migrations, application tests, security
cases and controlled performance workloads. Stop only that verified disposable
service afterward.

No LRMS database command was run in this continuation. Consumer A remains blocked,
with no confirmed package defect. Candidate package CI remains green from PR run #7;
website evidence remains as recorded above. Phase 7 and release readiness are still
blocked. PR #2 remains draft and unmerged.
