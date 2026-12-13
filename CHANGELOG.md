# DID-DJCore Changelog

## 1.1.0 (under review, unpublished)

- Adds separate environment controls for public registration and activation
  resend, preserving compatibility defaults while allowing projects to hide
  those routes independently.
- Adds a one-time initial-password invitation workflow for application-owned
  user provisioning. It requires an inactive user with an unusable password,
  keeps role/tenant/email-verification authorization in the consumer, and
  supports session and API completion without issuing API tokens.
- Adds a migration that preserves existing pending activation records and
  defaults them to the existing activation flow.
- Redacts activation, reset, and invitation URL credentials from DID-DJCore
  audit paths; regression tests cover each route family.
- Adds hybrid session/JWT integration guidance and aligns the installed
  human and AI-agent manuals with the 1.1.0 implementation.
- The DiD Official Website consumer team reports using the 1.1.0 wheel built
  from `120eca098773acb2c0ad50beee839fe0b8a86b63` against a fresh disposable
  MySQL test database: **61 passed, 0 skipped**, including migration 0003 and
  the MySQL fresh-schema test. This user-reported result does not verify an
  existing-data website upgrade, package invitation concurrency, or
  production deployment.
- Clarifies that public registration controls gate both package session/API
  registration, while activation-resend control applies only to the package
  session form. API/hybrid consumers must provide their own resend route,
  network and normalized-identifier budgets, shared cache policy, and neutral
  account-independent response.
- Extends the opt-in concurrent invitation integration check to verify the
  single successful result, user/password state, consumed invitation, and
  exactly one corresponding success audit event.
- Full suite with isolated Redis 7.4.12: **83 passed, 4 skipped**; Ruff,
  Django checks, migration consistency, and `git diff --check` passed. The
  skips are two disposable-database tests and two artifact-aware documentation
  tests. With the final candidate wheel/sdist supplied, documentation checks
  passed **11/11**. Both artifacts passed `twine check --strict`;
  installed-wheel `pip check` reported no broken requirements. The wheel and sdist contain
  migration `0003`, auth templates/static files, API/session examples, and
  version-matched human/AI docs; archive inspection found no bytecode, cache,
  or SQLite artifacts. Installed examples passed checks, migrations, and
  WSGI/ASGI imports.
- The full package suite with isolated Redis 7.4.12 reported **83 passed, 4
  skipped**; the skips were two opt-in database cases and two artifact-aware
  documentation cases. Artifact-aware docs checks separately passed **11/11**.
- GitHub Actions run [49114856131](https://github.com/Dedicated-IT-Developers/did_djcore/actions/runs/49114856131)
  passed the disposable legacy-consumer upgrade and invitation-concurrency
  tests on both engines: PostgreSQL **16.16** with psycopg **3.3.9**, and
  MariaDB **11.8.10-MariaDB-ubu2404** with PyMySQL **1.2.4**. The commands
  reported **1 passed, 1 deselected** each (the unselected parameter is the
  other database engine). Assertions verify preserved password/migration
  state and API login, then require exactly one of two invitation attempts to
  succeed, the expected active user/password, no pending invitation, and one
  matching success audit event. Each job used an ephemeral labeled database
  service and removed its generated database/container.
- The local Docker VFS previously hit `ENOSPC`; the passing Actions workflow
  is the repeatable disposable-service alternative. These checks do not
  verify migration against existing production data. `HOSTING.md` documents
  local prerequisites, test commands, CI behavior, and the cleanup boundary.
- mysqlclient production connectivity and all real provider deployment,
  proxy, storage ACL, and production Redis behavior remain unverified.
- This is an unpublished review version. No 1.1.0 tag, GitHub release, merge,
  deployment, or PyPI upload is part of this work.

## 1.0.0 (stable release, published 2026-12-07)

- Promotes the verified RC2 package to stable `1.0.0` without changing the
  authentication, migration, security, configuration, or hosting behavior.
- Updates the PyPI README and packaged human/AI entry points to stable,
  version-matched documentation links.
- The stable tag, GitHub release, and PyPI distribution were published after
  the final-tag and README-link checks. Historical stable review results were:
  full suite **60 passed, 8 skipped**;
  artifact-enabled documentation checks **10 passed, 0 skipped**; Ruff,
  `twine check`, `pip check`, and `pip-audit` passed. The skips remain opt-in
  Redis/database/provider checks.

## 1.0.0rc2 (published release candidate)

- Prepared the PyPI README and packaged entry-point documentation for the
  `v1.0.0rc2` tag; links remain version-scoped and must be checked after the
  tag exists and again on the rendered PyPI page.
- Carries the RC1 follow-up documentation fixes, including clean installed-doc
  discovery, the Redis/Channels dependency boundary, and I See Queue pilot
  compatibility evidence.
- Local verification: full suite **60 passed, 8 skipped**; artifact-enabled
  documentation checks **10 passed, 0 skipped**; Ruff, `twine check`,
  `pip check`, and `pip-audit` passed. The skipped tests are opt-in external
  Redis/database/provider checks.
- No tag, GitHub release, or PyPI upload is part of this review checkpoint.

## 1.0.0rc1 (published release candidate)

- Release-candidate version selected for the completed local upgrade and
  security verification work.
- Root README now routes developers and agents to version-matched installed
  documentation; added a concise agent quick reference and copyable
  `AGENTS.md` template. Reconciled predecessor AI-prompt paths and clarified
  that configuration examples are contextual.
- Expanded the authoritative configuration matrix with supported environment
  variables, defaults, accepted values, prerequisites, and development versus
  production behavior. Improved API/session example installation, protected
  workflows, and Redis guidance.
- Added automated documentation-link, configuration-alignment, out-of-root
  `.env` discovery, and wheel/sdist documentation-content checks.
- Corrected packaged agent-guide paths and migration references, separated
  activation hours from password-reset seconds in the configuration matrix,
  and made installed-doc discovery work via `importlib.util.find_spec`
  without importing Django settings. Added clean-wheel discovery coverage.
- Verified disposable consumer migrations with PostgreSQL 16.16 using
  psycopg 3.3.9 and MariaDB 11.8.10 using PyMySQL 1.2.4 plus a temporary
  consumer-local MySQLdb shim. `mysqlclient` remains unverified because its
  native development prerequisites were unavailable.
- Final local Redis-backed suite: 57 passed, 2 opt-in database tests skipped;
  wheel/sdist rebuild and isolated wheel installation passed. Provider
  deployments, provider Redis TLS/topology, object-storage/ACL behavior, and
  production database migration remain unverified.

## Pre-release development notes (historical)

These notes record verification and release planning at the time they were
written. Stable `1.0.0` was subsequently published on 2026-12-07; current
unpublished work is summarized under `1.1.0` above.

- Fix PyPI README navigation by using absolute links anchored to the pending
  `v1.0.0rc2` documentation tag. The release process must verify that the RC2
  tag exists before publishing, and verify a future stable `v1.0.0` tag before
  changing those links again; the published RC1 artifact is immutable and
  retains its original relative links.
- Verify the downloaded PyPI and GitHub RC1 wheel/sdist assets are byte-
  identical and contain the required package, human documentation, and
  AI-agent documentation. Verify clean PyPI-wheel doc discovery without
  importing configured Django settings.
- Document the `django-redis` versus `channels-redis` boundary for consumers
  using WebSockets and record the I See Queue pilot evidence separately from
  unverified provider/runtime behavior.
- Final stable-release review: 60 tests passed and 8 opt-in tests skipped;
  artifact-enabled documentation checks passed 10/10. The published RC1
  README cannot receive the verified link fix in place, so RC2 is the next
  review candidate before stable.
- Add isolated pytest settings and initial rate-limit tests; add WSGI/ASGI entry points to both bundled examples and resolve Ruff findings.
- Verify both example projects with Django system checks and migrations; import WSGI/ASGI entry points.
- Baseline verification: 6 tests passed, Ruff passed. Pytest emits eight Django `RemovedInDjango2028Warning` messages because package settings currently populate legacy `EMAIL_*` setting names; investigate migration to Django's `MAILERS` settings before Django 6.2+ support.
- Migrate generated Django email configuration to `MAILERS`; development/test verification now has 8 passing tests with no deprecation warnings.
- Add `Retry-After` to explicit API rate-limit responses and normalize password-reset identifiers with Unicode case folding.
- Add independent login and registration identifier budgets and hash limiter keys.
- Normalize trusted HTTPS scheme on ASGI requests.
- Login and registration network defaults changed; existing environment values retain precedence.
- Add end-to-end Django session and DRF API authentication tests covering registration, activation, login, logout, password reset, JWT refresh rotation, password-change revocation, and role permissions.
- Add trusted-proxy WSGI/ASGI tests for valid chains, untrusted peers, malformed headers, and proxy-chain boundaries.
- Add private-media tests for path overlap, traversal, and application-owned object authorization; add shared-identifier rate-limit tests across client IPs.

- Add private media storage and deployment diagnostics.
- Fix example user migrations and active superusers.
- Add a provider-neutral hosting and existing-database upgrade checklist, linked from the human and AI-agent entry points.
- Add opt-in real-Redis integration tests for atomic concurrent limiter buckets and fail-open/fail-closed outage behavior.
- Align package network rate-limit defaults with documented safer values and make inactive-account login responses generic to reduce account enumeration.
- Add disposable legacy-schema migration coverage and a locally verifiable production-settings hosting check.
- Add 100-attempt session/API shared-network tests that isolate package and DRF throttle layers, and add a disposable consumer upgrade test from `origin/main` through current migrations with password/authentication checks.
- Document a secure shared-network starting profile and explicitly list remaining consumer/provider verification work.
- Add consumer-level API-key scope, expiry, revocation, inactive-owner, and protected-endpoint tests.
- Add one authoritative configuration reference linked from the detailed human and AI-agent manuals, plus a defaults-alignment regression test.
- Preserve restrictive defaults while documenting an optional 120-per-minute classroom/shared-network profile with capacity assumptions and abuse tradeoffs; add 100-user successful session/API flow tests and real-Redis identifier-limit coverage.
- Make DRF throttle rate overrides effective at throttle instantiation instead of retaining an import-time rate snapshot.
- Add a complete upgrade checklist with evidence status and API-key rotation regression coverage; stabilize Redis concurrency tests against fixed-window boundary rollover.
- Add configurable `DATABASE_URL` parsing with explicit `DB_*` precedence, PostgreSQL/MySQL connection options, Redis key-prefix and socket settings, upload-count limits, session/CSRF lifetime controls, legacy PBKDF2-SHA1 compatibility, exact production-host validation, Permissions-Policy, and private-response cache helpers.
- Centralize configuration, hosting, private-media, object-storage, PWA/WebSocket, and platform guidance in the packaged human and AI-agent documentation; add coverage for the SQLite `:memory:` URL edge case and final installed-package inspection.
- Harden identifier throttling with Unicode case folding and reject public/shared cache directives from the private-response helper; add independent security-review regression coverage.
- Add local-only, opt-in PostgreSQL and MySQL/MariaDB consumer migration tests with unique disposable databases, old-package/current-package authentication checks, and cleanup; document exact Docker/driver commands and cache-control storage/revalidation semantics.
- Require labeled temporary Docker containers and explicit local URLs before disposable database tests connect; current isolated Redis 7.4.12 verification passes 57 tests with the two database tests skipped because their images/drivers are unavailable.
- Run the opt-in migration tests against fresh labeled PostgreSQL 16.16 and MariaDB 11.8.10 containers; both consumer-upgrade tests passed and all temporary containers were removed.

## 1.0.0

- First DID-DJCore release, based on django-project-core-settings 1.0.4.
- Renamed the Python package to `did_djcore` and the distribution to `did-djcore`.
- Bundled guided documentation and runnable samples in the installed package.
- Preserved the original Django app label and migration history for database compatibility.
- Added consistent API, session, and CLMS environment examples.
- Added support for the narrower CSP `wasm-unsafe-eval` keyword.
