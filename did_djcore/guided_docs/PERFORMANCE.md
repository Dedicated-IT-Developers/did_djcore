# Performance methodology (unreleased 1.2.0 work)

Keep the minimal settings import and security defaults. No new consumer settings,
runtime optimization, account-state cache, dependency or schema change is introduced
by Phase 6. Measure your own application before choosing optional middleware/sinks.
Do not lower Argon2 costs, bypass CSRF, remove rate limits or cache is_active/password
state for speed. API-key last_used_at currently writes on each accepted credential;
changing its accuracy requires a separate contract, not a hidden optimization.

## Reproduction (maintainer checkout or unpacked sdist)

Use isolated `.[full,dev]` dependencies. Run:

```text
python -m tests.benchmark_applications --repetitions 3 --output .qa-artifacts-phase6/applications.json
python -m tests.benchmark_rate_limit
python -m tests.benchmark_observability
python -m pytest tests/test_performance_contract.py
```

Only set DID_DJCORE_REDIS_URL to a dedicated disposable instance; production-shaped
benchmarks skip without it. The launcher creates and deletes marked temporary SQLite
databases, never reads a consumer database, and uses a unique Redis key prefix per
run. No cache clear is needed for benchmarks; integration tests DO clear Redis.
Never point either at a shared cache. Temporary keys expire; stop the owned service.

Application runs use dev/prod profiles and session/API/hybrid topology, fresh Python
processes, real Argon2 defaults, HTTPS test requests, two warmups, 20 cheap operations
and five expensive operations per workload. Three fresh-process repetitions are the
default. Email uses the memory backend. JSON contains raw per-run median/p95/p99,
serial operations/sec, instrumented SQL counts/writes, Windows working-set/peak
memory, import/build/setup times, runtime/CPU details and loaded optional modules.
SQL counts are measured separately, not included in reported timing. Memory is one
post-workload process snapshot (includes hashing), not a multiprocess worker budget.

These are Django test-client/service measurements, not network/server throughput.
Login/registration/password change/reset/setup rows are service calls, not complete HTML/API
form flows. JWT issue+refresh includes issuance, not refresh alone. API keys use an
explicitly scoped consumer endpoint; the package profile endpoint intentionally
rejects API keys without a declared scope. Session-only runs omit API URL imports.
Production-shaped validates a synthetic PostgreSQL configuration at build time, then
the benchmark-only settings replace it with its marked temporary SQLite DB before
Django setup. No PostgreSQL connection is opened. It measures TLS/cookie/CSP/Redis
settings, NOT a certified hosting
configuration: SQLite, memory email and an in-process client remain synthetic.
Fresh process does not imply cold filesystem cache. Small-n p95/p99 are descriptive
order statistics, not reliable tail estimates or SLOs. Existing Redis tests prove
concurrent admission separately; serial benchmark throughput is not concurrency load.

Logging microbenchmarks exclude external sink latency. First-attempt Redis consumes
one EVAL (with server-side operations); steady fixed consumes ADD/INCR, generally two
client round trips. DRF sliding uses get/set. These source-inspected counts are not
packet traces; connection health checks and new-window paths can add commands.
Parser microseconds are not justification for caching arbitrary configurations.

## Before/after and limits

No runtime optimization is retained without paired repeatable evidence. Consequently
there is no claimed before/after improvement: the measured candidate remains the
same runtime. Preserve account queries that enforce revocation and the existing
API-key timestamp write. PostgreSQL/MySQL timings/concurrency, full production server
load and lifecycle-enabled consumer model costs
remain explicit follow-up measurements; correctness has separate regression tests.
Repository-only benchmark results and skipped checks are recorded in the package-maintainer handoff; that internal handoff is not part of the consumer installation. Do not transfer microbenchmark deltas into capacity claims.

Reset includes token generation and a user refresh; setup includes account/pending
provisioning. These are labelled composite workloads, not isolated endpoint timings.
Four-thread throughput uses 80 anonymous in-process requests and closes thread-local
DB connections. It is not Gunicorn/Uvicorn or authenticated-load capacity.


## Phase 6 checkpoint

18/18 local benchmark rows and the available final checks are recorded in the
maintainer handoff (repository-only). PostgreSQL/MySQL and disposable consumer
pilots remain pending. Phase 7 is a separate
consumer-pilot phase; this is not a release-readiness or capacity certification.
