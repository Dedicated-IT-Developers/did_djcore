# DID-DJCore upgrade checklist

Published baseline: `1.1.0` at `61f4e32a841bac297271beed9d8bdff6d8e3c1af`.
Current branch: `feature/1.2.0-configuration-foundation`; uncommitted Phase 1-6
work targets unreleased 1.2.0, metadata and published artifacts remain 1.1.0.
Older phase/release entries are historical; see the current audit section at the end.

The table below records the prior 2026-12-13 checkpoint and is historical. The
current audit and verification checklist is appended at the end. Current source,
`DEVELOPMENT_HANDOFF.md`, and `ROADMAP.md` supersede dated historical rows. The
whole-workspace scan still finds intentionally preserved historical reports and old
ignored QA snapshots; fresh source examples and distribution archives are neutral. “Implemented and tested” means there is local
automated evidence. “Implemented; deployment-dependent verification pending”
means the package behavior is covered locally but the deployment/service
boundary was not available. “Intentionally project-owned” identifies a
consumer/deployment responsibility rather than a package defect. “Still
missing” identifies follow-up work rather than an unverified external
environment. Rows use short qualifiers after these four classifications when
they make the remaining boundary clearer.

| Requirement | Status | Evidence and remaining boundary |
| --- | --- | --- |
| Published 1.1.0 baseline | Published baseline; this branch remains uncommitted | The published commit/tag is `61f4e32a841bac297271beed9d8bdff6d8e3c1af`; working-tree metadata remains 1.1.0 while unreleased 1.2.0 candidate work is in progress. |
| 1.1.0 review artifacts and installed contents | Implemented and tested locally; unpublished | Fresh wheel/sdist built from the final review commit at `/tmp/did-djcore-1.1.0-runner-review-20261213/`; strict Twine checks pass. Wheel/sdist contain migration 0003, templates, static files, API/session examples, and human/AI docs, with no bytecode, cache, or SQLite files. Artifact-aware docs checks: 11 passed, 0 skipped. Clean target install passed `pip check`; installed docs were located without importing DID-DJCore or Django settings; both examples passed Django checks, migrations, and WSGI/ASGI imports. Exact artifact sizes and SHA-256 hashes are recorded in PR #1. |
| Independent public registration and activation-resend controls | Implemented, tested, and scope documented | `AUTH_PUBLIC_REGISTRATION_ENABLED` gates package session and API registration. `AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` gates only the package browser/session resend form and does not affect consumer-defined API routes. API/hybrid consumers must implement their own endpoint, apply network plus normalized-identifier limits (shared Redis for multiple workers), and return a neutral response. `README-HYBRID.md`, `README-API.md`, `AI agent docs/AUTH-HYBRID.md`, and the authoritative configuration table describe these boundaries. |
| Application-owned initial-password invitation | Implemented and tested on disposable PostgreSQL/MariaDB; production concurrency unverified | `send_initial_password_setup()` requires a saved, inactive user with an unusable password. Actions run [49113878357](https://github.com/Dedicated-IT-Developers/did_djcore/actions/runs/49113878357) passed the consumer-upgrade and two-worker invitation race on PostgreSQL 16.16/psycopg 3.3.9 and MariaDB 11.8.10/PyMySQL 1.2.4. Assertions require exactly one success, active user with expected password, consumed invitation, and exactly one matching success audit event. Each test drops only its generated database; Actions tears down its labeled service. Production database behavior, mysqlclient, and provider behavior remain unverified. |
| Authentication URL secrets in package audit records | Implemented and tested | `did_djcore/auth/audit.py` redacts uid/token segments for activation, reset, and invitation route families; `tests/test_audit.py` checks the path and emitted records. Proxy, web-server, and external access-log handling remains deployment-specific. |
| Session/JWT hybrid workflow guidance | Implemented and documentation-checked | `README-HYBRID.md` and `AI agent docs/AUTH-HYBRID.md` describe the package's JWT-only API, session CSRF boundary, route controls, and project-owned authorization. Installed-wheel/example verification is recorded in the current handoff. |
| Preserve package rename and original Django app/migration label | Implemented and tested | `did_djcore/migrations/`; `tests/test_consumer_upgrade.py` migrates a disposable old-package consumer and checks migration records. |
| 1.1.0 migration and invitation concurrency on disposable PostgreSQL/MariaDB | Implemented and tested in GitHub Actions; production database migration remains unverified | Workflow run 49113878357 passed `tests/test_disposable_database_migration.py` on PostgreSQL 16.16/psycopg 3.3.9 and MariaDB 11.8.10/PyMySQL 1.2.4 (**1 passed, 1 deselected** per job). It covers legacy `origin/main` consumer upgrade, preserved hash and migration records, package tables, API login, and the two-worker one-success invitation race with final user/invitation/audit assertions. The earlier local Docker `ENOSPC` attempt is superseded for disposable CI coverage; existing-production-data migration remains unverified. |
| Upgrade legacy consumer data, passwords, and auth behavior | Implemented and tested in disposable CI; production database migration remains unverified | The successful Actions run uses a uniquely generated database on a newly created service container, verifies the old password hash, migration records, package tables, and API login, then exercises invitation consumption. Each generated database is dropped in `finally`; GitHub tears down the labeled container. The separate a consumer website report remains user-reported: 61 passed on a fresh disposable MySQL DB with the wheel from `120eca0`; it does not verify an existing-data upgrade. |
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
| a consumer website MySQL consumer pilot | User-reported fresh-database integration; existing-data upgrade and production unverified | User reports the website ran the `1.1.0` wheel built from `120eca098773acb2c0ad50beee839fe0b8a86b63` against a fresh disposable MySQL test database: **61 passed, 0 skipped**; migration 0003 and the MySQL fresh-schema test passed. This is not an independently run package-suite result and does not verify an existing-data upgrade, package invitation concurrency, or production deployment. |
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
- a consumer website MySQL pilot (user-reported, not independently run by
  this package task): **61 passed, 0 skipped** with the 1.1.0 wheel built from
  `120eca098773acb2c0ad50beee839fe0b8a86b63`, using a fresh disposable MySQL
  test database. Migration 0003 and the MySQL-specific fresh-schema test
  passed. The report does not establish that website's existing-data upgrade,
  package invitation concurrency, or production deployment.
| Real provider deployment and existing production DB migration | Still unverified | No cPanel/Render/Windows/IIS deployment or production database was contacted. |
| Disposable MySQL/PostgreSQL migration | Implemented and tested locally; production migration unverified | Fresh labeled `postgres:16` (16.16) and `mariadb:11` (11.8.10) containers passed the opt-in migration tests. No production or existing database was contacted. |

No merge, deployment, or PyPI publication is part of this checkpoint.

## Phase 1 foundation (unreleased)

- [x] Separate local feature branch; main/v1.1.0 unchanged.
- [x] Preserve valid environment names/defaults and process precedence.
- [x] Add effective security diagnostics and explicit startup validation API.
- [x] Document CORE_OVERRIDES scope, role redirects and profile import caching.
- [x] Separate maintainer and bundled consumer documentation; remaining roadmap.
- [x] Run tests, checks, migration consistency, lint and build verification.
- [ ] Complete service-backed PostgreSQL/MySQL/Redis verification for release.
- [ ] Run disposable consumer A and consumer B integrations before upgrades.
- [ ] Complete future roadmap and authorized release versioning; not release-ready.

## Phase 2 authentication extensions (unreleased)

- [x] Preserve Phase 1 and original branch/main/tag; no consumer edits.
- [x] Shared opt-in registration form with explicit safe scalar assignments.
- [x] Account/profile rollback and sanitized unique-constraint failures.
- [x] Credential-free transactional and post-commit completion events.
- [x] Generic callback failures across session/API change/reset/setup.
- [x] Opt-in username/email matching; collision and backend-order protection.
- [x] Default-database extension guard before writes; raw POST filtering.
- [x] Consumer guides, AI guides, configuration reference and examples updated.
- [ ] Real Redis/PostgreSQL/MySQL tests (Docker engine unavailable locally).
- [ ] Disposable consumer pilots and production-shaped deployment review.

See DEVELOPMENT_HANDOFF.md for fresh Phase 2 verification, not Phase 1 results.
No Phase 3 implementation, migration, dependency or published version change.

### Phase 2 verification checkpoint

- [x] 39 focused extension tests passed; full artifact-enabled suite: 141 passed.
- [x] Django checks, migration consistency, Ruff and git diff --check passed.
- [x] Fresh wheel/sdist, Twine, clean installation and bundled docs passed.
- [x] Main/tag baseline unchanged; consumers untouched; no publish/push/merge/tag.
- [ ] Six external Redis/database cases remain skipped (Docker daemon unavailable).

Phase 2 is ready for review, not full 1.2.0 release readiness. Exact remaining
release/service checks and resume context are in DEVELOPMENT_HANDOFF.md.

## Phase 3 rate limiting (unreleased)

- [x] Preserve Phase 1/2 working changes, main/tag, version and migrations.
- [x] Bounded explicit durations; backward-compatible legacy package/DRF syntax.
- [x] Independent opt-in first-attempt selectors; fixed/sliding defaults retained.
- [x] Atomic Redis count/expiry/TTL; fail-closed production and private cache keys.
- [x] Document DRF namespace reset and rate/mode-change rollout impacts.
- [x] Session/JWT/shared-network tests and real Redis concurrency/expiry/outages.
- [x] Four-process and 32-thread real Redis tests; no LocMem atomicity claim.
- [x] Consumer/AI/maintainer guides, configuration, hosting, roadmap and handoff.
- [x] Local parsing/cache benchmarks recorded with topology and limitations.
- [x] Final full suite: 212 passed, 2 skipped (MySQL/PostgreSQL integration).
- [x] Django checks, migration consistency, Ruff, diff check, wheel/sdist/Twine.
- [x] Clean-target installed-wheel runtime and bundled-documentation verification.
- [ ] Disposable MySQL/PostgreSQL checks (required Docker daemon unavailable).
- [ ] Disposable consumer pilots and production/provider deployment review.
- [ ] Remaining roadmap and authorized versioning/release verification.

Phase 3 is ready for review, not full 1.2.0 release readiness. Real Redis was tested
using an ephemeral WSL instance, superseding Phase 2's Redis availability limitation.
See DEVELOPMENT_HANDOFF.md for commands, samples, compatibility impacts and gaps.

## Phase 4 lifecycle (unreleased, complete for review)

- [x] Preserve Phase 1-3 work, main/tag, package version and migration history.
- [x] Opt-in consumer Boolean restrictions; middleware and JWT/session authenticators.
- [x] Recovery allowlist, admin denial, refresh denial and hybrid CSRF preservation.
- [x] Transactional completion clears state; validation/hook failures roll back.
- [x] Password-invalidating revocation, deactivation/reactivation, API-key cancellation.
- [x] Invitation credential binding prevents cancelled links reviving on re-invitation.
- [x] Stale password-operation rejection and consistent user-before-key lock order.
- [x] Configuration checks, consumer/AI/maintainer guides and service examples.
- [x] Full suite with disposable Redis and artifacts: 225 passed, 2 skipped.
- [x] Checks, migration consistency, Ruff, diff check, builds, Twine and clean install.
- [ ] Real PostgreSQL/MySQL lock contention and migration integrations (Docker unavailable).
- [ ] Consumer pilots, provider deployment review and remaining release gates.

No Phase 5 implementation or release authorization implied. See handoff for exact
credential guarantees and existing-token upgrade/rollback limitations.


## Phase 5 logging and observability (unreleased)

- [x] Preserve defaults, all prior work, version, migrations and consumer boundaries.
- [x] Review lifecycle closure; add reactivation recovery/reissued invitation tests.
- [x] Optional JSON console, private rotating file and standard external handlers.
- [x] Optional trusted-peer request IDs, sync/async isolation and CORS exposure.
- [x] Redaction before external handlers; best-effort failures; committed completion events.
- [x] Session login, API-key/account and opt-in rate outcome events.
- [x] DB audit and health endpoints evaluated/deferred with documented rationale.
- [x] Consumer/AI/maintainer guides and manifest test-helper inclusion.
- [x] Full suite: 252 passed/2 skipped; sdist: 251 passed/3 skipped; real Redis and installed-wheel checks.
- [x] Final handoff outcomes and artifact/ref inspection.
- [x] Dedicated disposable Redis shutdown was verified; unrelated services were left untouched.
- [ ] Disposable PostgreSQL/MySQL concurrency, consumer pilots and provider review.

No Phase 6 work or 1.2.0 release-readiness claim.


## Phase 6 performance (local checks complete; external gates pending)

- [x] Existing 18 benchmark rows verified; no rerun.
- [x] Focused tests 2 passed; full artifact-enabled suite 254 passed, 2 DB skips.
- [x] Django, migrations, Ruff, pip check, diff check.
- [x] Fresh isolated wheel/sdist, strict Twine, package inspection and installed docs.
- [ ] Final unpacked-sdist run including Phase 6 benchmark files.
- [ ] PostgreSQL/MySQL concurrency/integration; Docker unavailable.
- [ ] Redis process shutdown return/port verification.
- [ ] Phase 7 disposable consumer A and consumer B pilot (not started).

No optimization retained; no release authorization.


## Current neutrality and documentation audit (2026-12-21)

- [x] Preserve branch, baseline, 1.1.0 tag/artifacts, and existing Phase 1?6 work; no consumer checkout changed.
- [x] Generalize shipped sample LMS/sample product/sample brand application examples and remove the branded metadata description; preserve `NOTICE` upstream attribution and DID-DJCore identity.
- [x] Add consumer-facing released-vs-unreleased feature inventory and link from consumer/agent entry points.
- [x] Correct stale ?under review? and ?release candidate? labels found in current entry/configuration guides.
- [x] Scan source/docs/examples/tests/config/CI/filenames and fresh wheel/sdist for consumer names/domains; review historical exceptions. Old ignored installed/Phase 5 QA snapshots still contain prior copied artifacts and were preserved.
- [x] Documentation checks 14 passed; full source suite 237 passed/21 skipped; exact final extracted-sdist suite 236 passed/22 skipped; final artifact docs checks 14 passed. Django check, migrations, Ruff, pip check, diff, build, strict Twine and installed-doc discovery passed.
- [ ] Redis cleanup blocked: Windows endpoint timed out and WSL returned E_ACCESSDENIED; no process was stopped without identity confirmation.
- [x] At the time of this neutrality audit, Phase 7 pilots had not started; see the later Phase 7 section below.


## Phase 7 local candidate review (2026-12-21; incomplete)

- [x] Preserve expected branch, baseline, published tag and source package version 1.1.0.
- [x] Build clearly labelled, local-only `1.2.0rc0+phase7.local` wheel/sdist under ignored `.qa-artifacts-phase7`; strict Twine passed.
- [x] Create sanitized disposable copies of consumer A and consumer B without `.git`, `.env`, virtualenvs, databases, media or backups; originals remained unchanged.
- [x] Consumer B paired tag-built 1.1.0 and candidate settings/system checks, fresh SQLite migrations and `config.tests`: 8 passed under each artifact.
- [x] Synthetic existing-data rehearsal: baseline 1.1.0 created a user, pending password-setup state and hashed API-key row; candidate migration reported no pending migrations and preserved all three on SQLite.
- [x] Consumer A candidate settings inspection; with synthetic role settings, startup reached MySQL system checks. An unidentified 3306 responder rejected dummy credentials; no migration or database write was attempted.
- [x] Current package suite after avoiding minute-boundary flakiness in one burst test: 233 passed, 25 skipped; Ruff, pip check and diff check passed.
- [x] Fresh candidate wheel/sdist after final docs/test updates; strict Twine; archive neutrality/contents and installed-doc discovery checks.
- [x] Exact extracted candidate sdist full suite: 236 passed, 22 skipped. Skips are unavailable external Redis/database integrations and checkout-dependent probes.
- [ ] Disposable PostgreSQL/MySQL and dedicated Redis verification. Existing PostgreSQL/MariaDB CI and newly added Redis CI job run only on pull requests; neither ran for this unpushed candidate.
- [ ] Full consumer A candidate tests/migrations/performance; current MySQL requirement blocks execution. Consumer B full session/JWT/hybrid and permission/revocation matrix remains incomplete; its synthetic SQLite migration rehearsal is not a production DB guarantee.
- [ ] Consumer permission/role/revocation, shared-network Redis/rate, production logging/proxy and realistic performance comparisons.

### Phase 7 CI safety follow-up (2026-12-21)

- [x] Added `tests/disposable_services.py`: destructive integration tests require an explicit labelled Docker container and a loopback URL port mapped from that exact container; database admin and target URLs are both checked. Redis integration fixtures apply the same guard before cache clearing.
- [x] Focused guard/integration command: 7 passed, 21 skipped. Skips were 19 Redis cases without `DID_DJCORE_REDIS_URL` and 2 DB cases without the explicit integration acknowledgement/service configuration.
- [x] Workflow visually reviewed: PR-only, read-only contents permission, pinned action SHAs, isolated labelled PostgreSQL/MariaDB/Redis service containers, synthetic test credentials, no repository secrets, checkout credentials disabled.
- [ ] Workflow YAML/action syntax parser unavailable locally; workflow not executed because candidate is unpushed and no PR was created. PostgreSQL, MariaDB and Redis service jobs remain unverified.
- [x] Rebuilt local candidate after test-guard/documentation changes; strict Twine and documentation/archive tests passed (14 passed), archive neutrality scan 0 hits, 79 bundled guided-doc files in each artifact. Latest SHA256 values are in `DEVELOPMENT_HANDOFF.md`.
- [x] Exact extracted-sdist suite after test-guard changes: 243 passed, 22 skipped; source suite: 240 passed, 25 skipped.

### Phase 7 paired consumer follow-up (2026-12-21)

- [x] Repeated Website checks in fresh sanitized copies using separate published 1.1.0 and candidate overlays: package identity verified (1.1.0 vs `1.2.0rc0+phase7.local`), Django check clean, fresh disposable SQLite migrations passed, and existing `config.tests` passed 8/8 for each.
- [x] Full Website suite rerun with the same synthetic `media/default-user.jpg` fixture in both isolated copies: **83 passed, 1 skipped each**. The single skip is the consumer's MySQL-only schema assertion. A first baseline attempt failed because sanitization had omitted that fixture; after adding only a synthetic asset, both artifacts passed.
- [x] Existing-data SQLite rehearsal: 1.1.0 created a synthetic account with role/email-verification state, real password hash, pending password-setup record, and API-key hash/scopes. Candidate had no migrations pending and asserted all values preserved.
- [x] Package-level neutral tests cover session, API/JWT and hybrid behavior; disposable GitHub CI run 5 passed PostgreSQL 1/1, MariaDB 1/1 and Redis 19/19 (each DB job deselected the other backend case).
- [ ] LRMS compatibility is blocked: copied settings require MySQL and no dedicated disposable MySQL service was available for the consumer pilot. Existing/unidentified host services were not used.
- [ ] Full consumer permission/ownership, invitation and forced-change matrix, Redis rate behavior in each app, logging/proxy integration, and controlled paired performance remain unverified. The SQLite test durations are not treated as performance evidence.

Phase 7 is incomplete. 1.2.0 is not release-ready; no consumer pin, real DB,
tag, release, commit, push or publication changed.
