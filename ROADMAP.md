# DID-DJCore 1.2.0 roadmap (unreleased)

Published baseline: `61f4e32a841bac297271beed9d8bdff6d8e3c1af` (1.1.0).
The package version and published artifacts remain 1.1.0. This branch is an
unreleased candidate; no merge, tag, push or publication is implied. Preserve
valid 1.1.0 defaults. See the bundled [feature inventory](did_djcore/guided_docs/FEATURE-INVENTORY.md)
for API/default/applicability and verification status.

| Phase / priority | Scope | State and acceptance |
|---|---|---|
| 1 / P0 configuration foundation | Validation, production security, public API and audience-specific docs | Implemented in working tree; focused/full local suite and Django checks passed. Consumer override compatibility and release artifact checks remain gates. |
| 2 / P1 authentication extensions | Registration fields/validation, transactional and post-commit password hooks, optional username-or-email login | Implemented opt-in; email-only/no-hook defaults preserved. Tests cover session/API, collisions, validation and rollback. Real DB race matrix remains pending. |
| 3 / P1 rate windows | Bounded explicit durations and opt-in atomic first-attempt windows | Implemented; old package fixed windows and DRF sliding defaults preserved. Dedicated Redis tests passed; provider behavior remains pending. |
| 4 / P1 lifecycle | Forced password change and deactivation/revocation services | Implemented opt-in with no package migration; supported middleware/auth paths documented. Real PostgreSQL/MySQL concurrency remains pending. |
| 5 / P2 observability | Optional JSON/file logging, correlation IDs and redacted audit events | Implemented opt-in; no DB audit/health endpoint. Host retention/proxy and multi-worker behavior require deployment review. |
| 6 / P2 performance | Reproducible development/production-shaped session/API/hybrid baselines | 18/18 scenario repetitions recorded and local verification completed. No runtime optimization retained. Synthetic SQLite/test-client results are not production capacity guarantees. |
| 7 / P1 consumer pilots | Disposable copies of representative consumer projects, each compared with 1.1.0 | In progress, partial evidence only: consumer B paired fresh-copy checks passed under both 1.1.0 and candidate (Django check, fresh SQLite migrate, full suite 83 passed/1 MySQL-only skip); synthetic account/setup/API-key data survived candidate opening the baseline DB. Consumer A requires MySQL and remains blocked without an isolated service. Package PG/MariaDB/Redis CI passed, but consumer API/hybrid/security/performance matrix remains incomplete. No real consumer files changed. |
| Release / P0 | Full candidate test, database matrix, package artifacts/docs, security review, compatibility and consumer evidence | Not ready. PostgreSQL/MySQL/Redis candidate verification, consumer A pilot, session/JWT/hybrid and security/permission matrix, realistic performance comparison, supported environment matrix and release/version authorization remain gates. |

## Phase 7 dependencies and acceptance

Use `docs/CONSUMER-INTEGRATION-PLAN.md` as a test plan only. Prepare sanitized
synthetic fixtures and disposable service copies; record each consumer baseline,
lockfile, runtime and exact candidate artifact digest. First run each consumer's
existing tests unchanged against its 1.1.0 pin, then compare candidate settings,
authentication/authorization, registrations and invitations, lifecycle/revocation,
migrations against copied data, shared-network rate limits, logging and workload
performance. Use PostgreSQL/MySQL where each consumer supports them and dedicated
Redis. Do not use SQLite evidence to claim production database concurrency.
Acceptance requires no permission/revocation/privacy regression, documented
configuration compatibility, preserved synthetic existing data, no unexplained
performance/query/write regression and explicit rollback notes. Consumer upgrade
or dependency-pin changes are separate authorized work after evidence review.

Database audit persistence, health/readiness endpoints, first-attempt defaults,
new temporary-password schemes and broader performance optimizations remain
unplanned/deferred unless a concrete requirement and separate design justify them.
Existing one-time setup invitations are preferred to shared/default passwords.

Phase 7 review update (2026-12-21): a local test-only `1.2.0rc0+phase7.local`
wheel/sdist is under ignored `.qa-artifacts-phase7/candidate-dist`; this is not a
release or source version change. Consumer B's disposable copy passed settings checks,
fresh SQLite migrations and 8 tests under both the tag-built 1.1.0 wheel and candidate.
A synthetic user, setup invitation state and hashed API-key row created under 1.1.0
survived candidate migration; no migrations were pending. Consumer A reached MySQL system checks, but the
configured 3306 responder rejected synthetic credentials and could not be identified
as disposable; no database test/migration was attempted. Docker is unavailable and
Redis was not verified as a dedicated service. The package suite passed 233 tests / 25
skipped after a burst-test window was extended to prevent wall-clock minute-boundary
flakiness (test only). Final candidate artifacts and extracted-sdist checks passed.
Phase 7 and release readiness remain blocked on isolated DB and Redis services,
Consumer A tests, the full auth/security matrix and meaningful performance comparisons.
