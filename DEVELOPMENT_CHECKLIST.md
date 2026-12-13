# DID-DJCore upgrade checklist

Published stable version: `1.0.0` (`v1.0.0`, released 2026-12-07).
Current branch review version: `1.1.0` (unpublished; no tag or release).

This checklist reconciles the approved upgrade work with the current source
and `DEVELOPMENT_HANDOFF.md`. “Implemented and tested” means there is local
automated evidence. “Implemented; deployment-dependent verification pending”
means the package behavior is covered locally but the deployment/service
boundary was not available. “Intentionally project-owned” identifies a
consumer/deployment responsibility rather than a package defect. “Still
missing” identifies follow-up work rather than an unverified external
environment. Rows use short qualifiers after these four classifications when
they make the remaining boundary clearer.

| Requirement | Status | Evidence and remaining boundary |
| --- | --- | --- |
| Current 1.1.0 package and release state | Implemented and tested locally; unpublished | `pyproject.toml` and packaged entry points identify `1.1.0`; this branch is under review. No 1.1.0 tag, GitHub release, merge, deployment, or PyPI upload has occurred. |
| 1.1.0 review artifacts and installed contents | Implemented and tested locally; unpublished | Fresh wheel/sdist built from the final review commit at `/tmp/did-djcore-1.1.0-runner-review-20261213/`; strict Twine checks pass. Wheel/sdist contain migration 0003, templates, static files, API/session examples, and human/AI docs, with no bytecode, cache, or SQLite files. Artifact-aware docs checks: 11 passed, 0 skipped. Clean target install passed `pip check`; installed docs were located without importing DID-DJCore or Django settings; both examples passed Django checks, migrations, and WSGI/ASGI imports. Exact artifact sizes and SHA-256 hashes are recorded in PR #1. |
| Independent public registration and activation-resend controls | Implemented, tested, and scope documented | `AUTH_PUBLIC_REGISTRATION_ENABLED` gates package session and API registration. `AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` gates only the package browser/session resend form and does not affect consumer-defined API routes. API/hybrid consumers must implement their own endpoint, apply network plus normalized-identifier limits (shared Redis for multiple workers), and return a neutral response. `README-HYBRID.md`, `README-API.md`, `AI agent docs/AUTH-HYBRID.md`, and the authoritative configuration table describe these boundaries. |
| Application-owned initial-password invitation | Implemented and tested on disposable PostgreSQL/MariaDB; production concurrency unverified | `send_initial_password_setup()` requires a saved, inactive user with an unusable password. Actions run [49113878357](https://github.com/Dedicated-IT-Developers/did_djcore/actions/runs/49113878357) passed the consumer-upgrade and two-worker invitation race on PostgreSQL 16.16/psycopg 3.3.9 and MariaDB 11.8.10/PyMySQL 1.2.4. Assertions require exactly one success, active user with expected password, consumed invitation, and exactly one matching success audit event. Each test drops only its generated database; Actions tears down its labeled service. Production database behavior, mysqlclient, and provider behavior remain unverified. |
| Authentication URL secrets in package audit records | Implemented and tested | `did_djcore/auth/audit.py` redacts uid/token segments for activation, reset, and invitation route families; `tests/test_audit.py` checks the path and emitted records. Proxy, web-server, and external access-log handling remains deployment-specific. |
| Session/JWT hybrid workflow guidance | Implemented and documentation-checked | `README-HYBRID.md` and `AI agent docs/AUTH-HYBRID.md` describe the package's JWT-only API, session CSRF boundary, route controls, and project-owned authorization. Installed-wheel/example verification is recorded in the current handoff. |
| Preserve package rename and original Django app/migration label | Implemented and tested | `did_djcore/migrations/`; `tests/test_consumer_upgrade.py` migrates a disposable old-package consumer and checks migration records. |
| 1.1.0 migration and invitation concurrency on disposable PostgreSQL/MariaDB | Implemented and tested in GitHub Actions; production database migration remains unverified | Workflow run 49113878357 passed `tests/test_disposable_database_migration.py` on PostgreSQL 16.16/psycopg 3.3.9 and MariaDB 11.8.10/PyMySQL 1.2.4 (**1 passed, 1 deselected** per job). It covers legacy `origin/main` consumer upgrade, preserved hash and migration records, package tables, API login, and the two-worker one-success invitation race with final user/invitation/audit assertions. The earlier local Docker `ENOSPC` attempt is superseded for disposable CI coverage; existing-production-data migration remains unverified. |
| Upgrade legacy consumer data, passwords, and auth behavior | Implemented and tested in disposable CI; production database migration remains unverified | The successful Actions run uses a uniquely generated database on a newly created service container, verifies the old password hash, migration records, package tables, and API login, then exercises invitation consumption. Each generated database is dropped in `finally`; GitHub tears down the labeled container. The separate DiD Official Website report remains user-reported: 61 passed on a fresh disposable MySQL DB with the wheel from `120eca0`; it does not verify an existing-data upgrade. |
| `DATABASE_URL` precedence and connection options | Implemented and tested locally; production mysqlclient/provider compatibility pending | `settings/builder.py` parses SQLite/PostgreSQL/MySQL URLs; explicit `DB_*` values override URL components; PostgreSQL `sslmode`, MySQL CA/cert/key/charset, and connect timeout are mapped. Disposable PostgreSQL 16.16 with psycopg 3.3.9 and MariaDB 11.8.10 with PyMySQL shim exercised the paths. `mysqlclient` could not build because native development libraries were unavailable. |
| Replace deprecated email settings with `MAILERS` | Implemented and tested | `did_djcore/settings/builder.py`, mailer regression test, and `tests/test_hosting_config.py`; no deprecation warnings in the local suite. |
| Secure settings, HTTPS, cookies, HSTS, hosts, SMTP, and fail-closed Redis | Implemented and locally tested | `did_djcore/checks.py`, production settings subprocess check, and example `manage.py check --deploy` history. Provider secrets, TLS termination, and real service behavior remain unverified. |
| Session registration, activation, login, logout, reset, roles | Implemented and tested | `tests/test_auth_flows.py`; valid and inactive-account flows are covered. |
| API registration, login, JWT refresh rotation/revocation, password change, roles | Implemented and tested | `tests/test_auth_flows.py`; refresh reuse and password-change revocation are asserted. |
| Account-enumeration resistance | Implemented and tested | Generic inactive/invalid login responses and neutral registration/reset/activation behavior are tested and documented in the AI security guide. |
| Restrictive default rate profile | Implemented and tested | 100 distinct same-IP attempts reach 429 at `10/m`, `5/m`, `10/min`, and `5/min`; identifier budgets remain `20/m` and `5/h`. |
| Optional 100-user classroom/shared-network profile | Implemented and tested locally | `CONFIGURATION.md`, hosting guide, env example, and `test_classroom_profile...`; 100 valid session/API logins and registrations succeed with all applicable package/DRF layers. Not a provider capacity guarantee. |
| Cross-IP identifier limits and Redis concurrency/outage behavior | Implemented and locally tested; provider behavior unverified | Local-memory tests and this review's isolated Redis server `7.4.12` run cover normalized identifiers across IPs, atomic bucket concurrency, and fail-open/fail-closed behavior. The four opt-in Redis tests passed. Provider Redis TLS/topology/authentication, hosting configuration, and production behavior remain unverified. |
| Redis key prefixes, socket timeouts, health checks, and configuration | Implemented and unit-tested; provider behavior pending | `_cache()` maps `REDIS_KEY_PREFIX`, connect/read timeouts, and health-check interval into django-redis options; isolated Redis tests verify operation, not provider topology/TLS. |
| DRF/package throttle configuration overrides | Implemented and tested | `SafeRateThrottle.get_rate()` reads current DRF settings; classroom test proved the effective runtime profile rather than an import-time default. |
| Trusted proxy WSGI/ASGI handling | Implemented and tested locally | `tests/test_http.py` covers trusted peers, chains, malformed headers, and untrusted peers. Provider load balancer/header sanitization remains unverified. |
| Private media overlap, traversal, and object authorization | Implemented and tested locally | `tests/test_private_media.py` covers storage path controls and owner-authorized download. Web-server, CDN, backup, bucket, and filesystem ACL behavior remain unverified. |
| Permissions-Policy and private-response cache controls | Implemented and tested | `SecurityHeadersMiddleware`, `mark_private_response()`, configurable `CORE_PERMISSIONS_POLICY`, and `CORE_PRIVATE_RESPONSE_CACHE_CONTROL`; `private, no-store`, `private, max-age=N`, and `private, no-cache` semantics are documented, while public/shared directives are rejected. Consumers must still authorize the object. |
| Upload body, field-count, and file-count controls | Implemented and unit-tested | Builder maps `MAX_UPLOAD_BYTES`, `MAX_MEMORY_UPLOAD_BYTES`, `MAX_UPLOAD_FIELDS`, and `MAX_UPLOAD_FILES` to Django upload settings; content/ownership validation remains application-owned. |
| Production secret and exact-host validation | Implemented and tested locally | Production requires secret, HTTPS origin, explicit hosts, and rejects wildcard/leading-dot hosts by default; provider secret injection and TLS edge remain unverified. |
| Configurable session lifetime, CSRF cookies, and legacy hashers | Implemented and unit-tested | Builder exposes session/CSRF age and session behavior knobs, validates SameSite values, and retains PBKDF2-SHA1 for reading legacy rows while preferring stronger hashers. |
| Private filesystem and object-storage integration boundary | Filesystem implemented/tested; object storage intentionally consumer-owned | `PrivateMediaStorage` and overlap checks are package-owned; S3-compatible backend, bucket policy, encryption, and presigned URL authorization belong to the consumer and are not supplied. |
| PWA and optional WebSocket support | Intentionally project-owned guidance | Configuration docs describe manifest/service-worker/push and ASGI/WebSocket origin/proxy boundaries; no package PWA or WebSocket server is implemented. |
| Separate Linux/Nginx, Windows/IIS, cPanel, Render, and Docker guidance | Implemented as guidance; provider behavior unverified | `HOSTING.md` has separate platform notes and keeps deployment-specific checks explicitly unverified. |
| Centralized, version-aligned human/AI docs and portable skill resources | Implemented and locally checked; portable skill intentionally not supplied | Root README now has one version-matched entry point; `CONFIGURATION.md` is the settings authority; `START-HERE.md`, AI quick reference, prompt prefixes, and copyable `AGENTS.md` are packaged. A separate portable skill would duplicate versioned docs, so it is intentionally not included. |
| API and session example completeness | Implemented and locally checked; production integrations pending | API/session examples now document clean installation, start-to-finish commands, protected features, `.env.example`, and local-vs-production Redis. Migrations, WSGI/ASGI imports, and Django checks pass; object storage, provider proxy, PWA, WebSocket, and external DB integrations remain consumer/provider work. |
| Documentation links, configuration alignment, and distribution docs | Implemented and tested locally | `tests/test_documentation.py` checks local Markdown targets, required docs, predecessor-path references, quick-reference paths, out-of-root `DJANGO_BASE_DIR`/`.env` loading, and clean-wheel installed-doc discovery without importing Django settings. Built wheel/sdist contents pass when `DID_DJCORE_DIST_DIR` and `DID_DJCORE_WHEEL_PATH` are set. |
| API-key hashing, scopes, expiry, inactive owner, revocation, rotation | Implemented and tested | `tests/test_api_keys.py` covers consumer endpoint scope gates, expiry, revocation, inactive owners, one-time secret storage, and rotation replacement behavior. Issuance remains trusted application code by design; no management UI is provided. |
| Human and AI-agent documentation consolidation | Implemented and locally checked; portable skill resource intentionally not included | `CONFIGURATION.md` is authoritative and linked from human/AI entry points; workflow snippets are labeled contextual and point back to the authority. `HOSTING.md`, security guidance, classroom profile, and package examples are aligned. A separate portable agent-skill package is not part of this distribution. |
| Wheel/sdist and installed package contents | Implemented and tested for stable review | Fresh stable wheel/sdist build, clean `1.0.0` wheel install, and 121/179-entry archive inspection passed; required migrations/examples/human/AI docs were present and no bytecode/cache/SQLite artifacts were found. |
| Published `1.0.0rc1` artifact parity | Implemented and tested | Downloaded PyPI wheel/sdist and GitHub release assets are byte-identical: wheel SHA-256 `df5b115207b77d3ee88f50acf756585fdbdabe08267bc3b56a9ed329669a0884`; sdist SHA-256 `b00479648c95b816a7536d12eb5de5269a7998d1485cbfdb89b33f029ed2d2c8`. Both archives contain the required code, migrations, templates, static files, examples, human docs, and AI docs. |
| PyPI-rendered README navigation | Implemented and tested locally; stable tag verification pending | Root README links are absolute and anchored to `v1.0.0`; regression coverage rejects relative links. Create `v1.0.0` only at the final reviewed commit, verify every GitHub target and the rendered PyPI links, then publish; the stable tag does not yet exist. |
| Clean installed-doc discovery from PyPI | Implemented and tested | Installed the downloaded PyPI wheel outside the repository with production variables absent; `importlib.util.find_spec` located `guided_docs/START-HERE.md` and read version-matched docs without importing `did_djcore` or configuring Django. |
| I See Queue consumer pilot compatibility | Consumer evidence positive; provider/runtime boundaries unverified | User-reported pilot: 93 tests passed and 5 skipped with Daphne excluded; SQLite migrations and legacy app label/migration graph passed; no confirmed package defect. MySQL/MariaDB, Redis, WebSockets, cPanel runtime, and Daphne/asyncio behavior remain unverified; the Windows Daphne hang reproduced with both old and new package environments. |
| DiD Official Website MySQL consumer pilot | User-reported fresh-database integration; existing-data upgrade and production unverified | User reports the website ran the `1.1.0` wheel built from `120eca098773acb2c0ad50beee839fe0b8a86b63` against a fresh disposable MySQL test database: **61 passed, 0 skipped**; migration 0003 and the MySQL fresh-schema test passed. This is not an independently run package-suite result and does not verify an existing-data upgrade, package invitation concurrency, or production deployment. |
| Redis cache versus Channels layer guidance | Implemented and documented | `HOSTING.md` now states `[redis]` supplies `django-redis` for Django cache/limiters, while Channels consumers must separately install/configure `channels` and `channels-redis`; they are not substitutes. |

Current verification on branch `work` (reviewed 2026-12-13):

- Full local SQLite/default-backend suite: **79 passed, 8 skipped**. The skips
  are four opt-in Redis cases, two opt-in disposable-database cases, and two
  artifact-aware documentation cases.
- Full package suite with an isolated Redis 7.4.12 container bound to
  `127.0.0.1`, test-only credentials, and no persistent volume: **83 passed,
  4 skipped**. Redis integration/auth tests were included and the container
  was removed. The skips are two disposable-database and two artifact-aware
  documentation tests. This successful run supersedes an earlier attempt
  that hit `ENOSPC` while pytest created temporary directories.
- Ruff, Django system checks, `makemigrations --check --dry-run`, and
  `git diff --check` passed. Documentation and disposable-test selection after
  the scope/audit assertions changed: **9 passed, 4 skipped** (the four skips
  were opt-in external DB and artifact checks).
- The three unused anonymous PostgreSQL/MariaDB test volumes created by this
  task were removed by ID after confirming no containers referenced them;
  they reclaimed about 360 MB. Other 28 volumes and all three pre-existing
  images were left untouched. The task-created isolated wheel-test venv and
  the failed run's `/tmp/pytest-of-agent/pytest-100` directory were also
  removed as reproducible temporary data.
- The earlier local PostgreSQL rerun could not create its labeled disposable container. Docker
  returned `mkdir .../vfs/dir/c92d05491a5bd4094c2b7f18bef7b7de18f120ce5799334349eab0422fa24972-init/usr/share/locale/zh_TW:
  no space left on device`. The affected workspace overlay is 7.9 GB total;
  after cleanup it remained 99% used with about 83 MB free. No database
  container started, and MariaDB was not attempted locally. No unrelated database,
  volume, image, or user file was removed.
- Runner/service inventory rechecked 2026-12-13: the connected environment
  has 79 MB free on `/`; Docker 29.9.2/VFS has cached PostgreSQL 16 and
  MariaDB 11 images but no running containers. No local database listener or
  database URL variables are configured. The prior PostgreSQL rootfs creation
  failed at about 423 MB free, so the current disk cannot safely host the
  test containers. Saved `did_djcore` and website cloud configurations are
  marked runnable but are not active runtimes and cannot be started/selected
  through this task's tools. GitHub Actions policy endpoints were not visible
  to the connected app (403), but the workflow run below confirms execution.
  No image, volume, or database data was removed or modified.
- The concurrency integration test verifies one successful completion,
  the expected usable password and active user, deletion of the invitation,
  and one success audit event associated with that user. These database
  assertions ran successfully against disposable PostgreSQL and MariaDB in
  GitHub Actions. Exact per-engine
  prerequisites and commands are in `did_djcore/guided_docs/HOSTING.md`;
  `-k postgres` and `-k mysql` each run the old-consumer upgrade and invitation
  race against a newly created, uniquely named disposable database. The added
  GitHub Actions workflow is `.github/workflows/disposable-db-integration.yml`.
- GitHub Actions run 49113878357 on commit `4386dc8fd4e6131c365627c1c43d57929e68ff17`:
  PostgreSQL 16.16/psycopg 3.3.9 ran
  `python -m pytest -q -rs tests/test_disposable_database_migration.py -k postgres`
  (**1 passed, 1 deselected**); MariaDB
  11.8.10-MariaDB-ubu2404/PyMySQL 1.2.4 ran
  `python -m pytest -q -rs tests/test_disposable_database_migration.py -k mysql`
  (**1 passed, 1 deselected**). Both include the legacy consumer upgrade, API
  login, and one-success invitation/user/invitation/audit assertions. This is
  disposable service evidence only; production data/provider checks remain
  unverified.
- Production Redis, provider deployments, proxy/header sanitization, storage
  ACLs, mysqlclient production connectivity, and production database
  migrations remain unverified. No production endpoint was contacted.
- DiD Official Website MySQL pilot (user-reported, not independently run by
  this package task): **61 passed, 0 skipped** with the 1.1.0 wheel built from
  `120eca098773acb2c0ad50beee839fe0b8a86b63`, using a fresh disposable MySQL
  test database. Migration 0003 and the MySQL-specific fresh-schema test
  passed. The report does not establish that website's existing-data upgrade,
  package invitation concurrency, or production deployment.
| Real provider deployment and existing production DB migration | Still unverified | No cPanel/Render/Windows/IIS deployment or production database was contacted. |
| Disposable MySQL/PostgreSQL migration | Implemented and tested locally; production migration unverified | Fresh labeled `postgres:16` (16.16) and `mariadb:11` (11.8.10) containers passed the opt-in migration tests. No production or existing database was contacted. |

No merge, deployment, or PyPI publication is part of this checkpoint.
