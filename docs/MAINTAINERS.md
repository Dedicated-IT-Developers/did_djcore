# Maintainer guide: DID-DJCore

## Routing and architecture

Package maintainers start here. Consumer developers start at the installed
package's guided_docs/START-HERE.md. The working tree contains unreleased 1.2.0 candidate changes while package metadata remains 1.1.0. Published 1.1.0 artifacts are unchanged; this working tree is not a release artifact.

- config/env.py loads one .env and parses environment values.
- config/runtime.py resolves and caches the profile at import time.
- settings/builder.py builds settings and validates environment inputs.
- config/validation.py diagnoses effective overrides without network/DB access.
- checks.py registers Django diagnostics; apps.py loads checks.
- auth/ contains session/API adapters, services, tokens, audit and limiters.
- http.py owns proxy, CORS and security-header middleware; private_media.py
  owns the private filesystem storage boundary, not object authorization.
- models.py and migrations/ own pending activation and hashed API-key state.
- guided_docs/ is shipped consumer guidance; tests/ is package verification.

## Development and verification

Use Python >=3.12 and an isolated virtual environment. Install `.[full,dev]`.
From the repository root run:

```text
python -m pytest
python -m django check --settings=tests.settings
python -m django makemigrations --check --dry-run --settings=tests.settings
python -m ruff check did_djcore tests
python -m build --no-isolation
python -m twine check dist/*
```

Tests use disposable SQLite; external PostgreSQL/MySQL/Redis tests require the
explicit opt-in configuration in their test modules and HOSTING.md. Never point
these at production. Existing test settings deliberately use a weak fast hasher;
deployment checks against them are not a production certification. Run production
checks in a disposable consumer with real production-shaped settings.

## Public compatibility policy

Supported configuration APIs: did_djcore.configure(overrides=None),
did_djcore.settings.builder.build_settings(overrides=None),
config.env env/env_bool/env_int/env_list/env_path/load_environment,
config.loader.deep_merge/get_config and config.validation.validate_settings.
Paths are relative to did_djcore. Underscore-prefixed helpers are private.
get_config reads CORE_CONFIG and returns the supplied fallback, not DEFAULTS.
configure mutates package exports; build_settings returns a fresh mapping.
Neither reloads the cached environment profile. Feature topology is determined
from environment before overrides; changing CORE_CONFIG flags alone cannot add
apps, middleware or authentication classes. Preserve these semantics in minors.

## Security design and migration policy

Keep process-environment precedence, prod TLS/cookie/HSTS defaults, shared Redis,
explicit origins and trusted peer boundaries. Checks diagnose final settings;
validate_settings is an explicit startup gate after consumer assignments, not a
replacement for all Django checks. Existing custom overrides are not silently
rewritten. Weak non-empty secrets warn; blank production secrets fail. Rotate
secrets deliberately with fallback planning and JWT/session impact assessment.
No migration is needed for Phase 1. Never rewrite published migration files.
Future schema changes need forwards upgrade tests on both database engines,
constraint/race tests, backup guidance and rollback limitations.

## Benchmark and release checklist

Measure before optimizing: cold startup/import time, steady-state memory,
query/cache operation counts, latency p50/p95/p99 and throughput for session,
JWT and hybrid apps. Record runtime versions, hardware, worker count, data size,
cache/database topology, warmup and repetitions. Disabled features and failures
must be measured separately. Do not benchmark password hashes with the test hasher.

Before release: run tests/lint/checks, migration consistency, build wheel/sdist,
inspect archives for secrets/caches and required docs, install wheel outside the
checkout, verify metadata/docs version agreement and compare baseline behavior.
Run disposable designated-consumer integrations before proposing
consumer upgrades. Verify actual provider TLS, proxy, storage and Redis behavior.
Update release notes and version-scoped URLs only during authorized release work.
No Phase 1 success makes the full 1.2.0 release ready.

## Phase 2 authentication extension responsibilities

auth/extensions.py defines RegistrationFields and immutable PasswordCompletion.
services.py owns transactional invocation; views/api only adapt transport. The
existing backend uses opt-in identifier matching and refuses fallback composition.
New Python settings are documented in the bundled AUTH-EXTENSIONS.md; no default
backend, model, migration, package version or environment variables changed.

Test registration validation/unique-constraint conflicts and profile rollback,
all three password operations with outer rollback, hook error redaction, session
and API failures, notification ordering, and incompatible aliases/backends.
tests/username_consumer.py uses a fresh subprocess and in-memory auth.User schema;
do not swap user models in the already-loaded main test registry. Real DB races
still need disposable PostgreSQL/MySQL execution; SQLite is not evidence for those.

Hook errors roll back default-database writes, but caller-held instances need
refresh after rollback. New extensions reject non-default user/pending write
routing before writes; arbitrary consumer profile code must honor the same alias.
Do not log callback exception strings or credentials. Consumer log-handler failure
must not turn a committed password change into an apparent failure. Notifications
are best-effort, not a durable outbox. Hooks clearing a consumer flag do not enforce
first-login policy. All consumer upgrades remain separate authorized tasks.

## Phase 3 rate-limit responsibilities

[Bundled rate guide](../did_djcore/guided_docs/RATE-LIMITING.md) is the consumer
contract. auth/rate_limit.py owns bounded parse_rate/parse_api_rate, consume and
fixed/atomic-first-attempt counters; auth/throttling.py adapts DRF scopes. The
public additions are explicit duration support and consume(key, rate, *, mode=None),
plus CORE_RATE_LIMIT_WINDOW_MODE and API_RATE_LIMIT_WINDOW_MODE. Script/helper
constants and internal key formats are implementation details, not extension APIs.

Builder validates rates/modes after its override merge; configuration_checks and
validate_settings diagnose later assignments (core.E027/E028/E029). No service
connections at startup validation. Legacy fixed keys remain unchanged; DRF keys
now HMAC identities and reset once on upgrade. Do not silently restore raw keys.

Run tests/test_rate_extensions.py plus existing authentication regressions. Real
Redis tests must verify concurrent admission, stable TTL, expiry, corrupt TTL,
transport behavior and outage handling; mock/LocMem tests cannot prove atomicity.
Run python -m tests.benchmark_rate_limit for five-repetition parser/cache medians.
Record versions/topology and do not confuse a loopback microbenchmark with request
p95 or production capacity. No parsing cache is introduced without evidence.
Review key loss/eviction/failover limits and retain noeviction service monitoring.
No migration, dependency, package-version or consumer-pin changes in Phase 3.

## Phase 4 architecture

lifecycle.py owns restriction policy, middleware and default-DB transactional
revocation services; lifecycle_authentication.py adapts JWT and CSRF-preserving
DRF sessions. Token bindings use existing password state; no schema migration.
Read [lifecycle contract](../did_djcore/guided_docs/LIFECYCLE.md) for supported
paths, invitation upgrade/rollback limits and consumer responsibilities. Test real
database lock ordering for user/key/pending operations before production release.
Tests add only a disposable SQLite Boolean column; never rebuild the sample
AbstractUser schema via dynamic schema_editor.add_field (inherited-field drift).


## Phase 5 observability

observability.py owns opt-in sync/async request correlation and startup logging
configuration. auth/audit.py owns recursive metadata redaction, safe JSON formatting,
best-effort delivery and scalar-only on-commit snapshots. Service completion events
are deferred until commit; attempted email delivery retains its existing timing.
Session login now emits its own events; no global auth signals (avoid duplicate API
login events). API-key/account events contain no key details. Rate event volume is
opt-in and records outcomes only, not private cache keys. No DB audit model or health
endpoint was justified in this phase. Read the [consumer contract](../did_djcore/guided_docs/LOGGING.md).

Public components: audit.audit, audit.JSONAuditFormatter,
observability.RequestIDMiddleware and observability.CorrelationFilter. Helper
configuration/context/callback functions are internal. Preserve existing LOGGING
Python override support. core.E036/E037 diagnose effective middleware order/public
file roots. Per-process file handlers cannot implement multi-worker safe rotation.
Audit handler exceptions must not roll back successful authentication; startup
configuration errors must remain actionable and must never echo supplied secrets.

Run tests/test_observability.py and lifecycle/auth regressions, then full checks.
python -m tests.benchmark_observability records five local repetitions (no I/O).
Measure external handler latency independently; no request-performance claims from
microbenchmarks. Test ASGI context isolation, exception cleanup, trusted/untrusted
IDs, CORS exposure, nested redaction, rotation, transaction rollback and sink failure.

MANIFEST.in now includes tests/**/*.py, maintainer Markdown and root handoff files.
Run the suite from an extracted sdist, not just the repository. Git-history consumer
upgrade rehearsal intentionally skips without a checkout; all normal unit/runtime
checks must run. External DB/Redis checks still require explicit disposable services.
Build under .qa-artifacts-phase5; never replace published dist artifacts. Inspect for
secrets, bytecode, databases, caches, environments, and required test helper files.


## Phase 6 benchmarking

Use [methodology](../did_djcore/guided_docs/PERFORMANCE.md) and
[consumer rehearsal plan](CONSUMER-INTEGRATION-PLAN.md). Benchmark helpers live under
tests/ and ship only in sdist; consumer guidance ships in both artifacts. No timing
threshold is asserted on noisy CI. Query budgets and next-request account freshness
are tested separately. No runtime optimization without paired reliable benefit.


## Versioned feature inventory

Use the bundled [feature inventory](../did_djcore/guided_docs/FEATURE-INVENTORY.md) to distinguish published 1.1.0 behavior from unreleased additions and their verification state. Update it with the consumer configuration reference when a public API changes.
