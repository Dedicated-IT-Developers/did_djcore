# Disposable consumer candidate plan (not executed)

Targets: two designated consumer applications (tracked internally; use isolated copies only). Do not edit either real project, dependency
pin, environment or database. An authorized follow-up creates two disposable copies
per consumer, one pinned to published 1.1.0 and one installed from the verification
wheel. Use sanitized synthetic fixtures and isolated DB/cache/mail/media per copy.
Never copy secrets, sessions, JWTs, API keys or production personal data. Record
consumer commit, dependency lock, Python/DB versions and candidate artifact digest.

1. Compare effective minimal settings/environment precedence, local/dev/prod, DB TLS,
   trusted proxies, CSRF/CORS/CSP, static/private media and disabled optional features.
2. Run existing consumer tests unchanged first. Verify email/optional username login,
   registration fields/disabled/public/invitation modes, roles, object ownership,
   teacher/student/admin permissions and custom authentication overrides.
3. Exercise setup/reset/change, hook rollback, forced-change recovery, revoked
   sessions/JWT access+refresh/API keys, deactivation/reactivation and invitation replay.
4. Fresh-install then upgrade a sanitized existing-data snapshot. Compare migration
   plans/counts/constraints on disposable PostgreSQL/MySQL. No working DB migrations.
5. Test shared-school-IP versus identifier budgets, fixed/first-attempt boundaries,
   Redis outages, privacy-safe keys, CSRF failures and concurrent admission.
6. Verify log redaction, correlated IDs through the real proxy, sink failure, private
   permissions/retention, and multi-worker logging. No database audit added silently.
7. Pair baseline/candidate runs on identical hardware, dependencies and synthetic
   datasets: alternate run order, warmups, >=5 repetitions and adequate samples for
   p95/p99. Compare startup/RSS, real HTTP session/JWT/hybrid requests, hash operations,
   SQL counts/writes, Redis commands and 1/4/16 worker load. Record absolute and relative
   deltas and confidence/variation; agree latency/resource budgets BEFORE accepting.
8. Acceptance: no authorization/revocation/privacy regression, unchanged valid 1.1.0
   defaults, upgrade data preserved, optional features explicit, and no unexplained
   query/write/latency increase. Archive evidence and rollback instructions, then seek
   separate consumer upgrade authorization. No release or real upgrade implied.

Pending: consumer access/rehearsal execution, real database services, production proxy
and load environment. This document is a plan, not evidence of consumer compatibility.

## Local candidate evidence (2026-12-21; partial, not acceptance)

- Candidate label: `1.2.0rc0+phase7.local`, built only under ignored package QA artifacts.
- Consumer B: sanitized copy, tag-built published 1.1.0 wheel and local candidate on
  `PYTHONPATH` in separate runs, process-only synthetic config and fresh disposable
  SQLite DBs. Both passed Django checks, migrations and `config.tests` (8/8 each).
  The 1.1.0-created SQLite database was then opened under the candidate: migration
  reported no pending operations and preserved a synthetic user, pending password
  setup state and hashed API-key row. No real `.env` or database was copied.
- Consumer A: sanitized copy, no secrets or DB copied. Candidate setup required the
  consumer's explicit student role configuration and then reached MySQL system
  checks. The responder at configured port 3306 rejected synthetic credentials and
  could not be verified as disposable. No database test or migration was attempted.
- Package suite: `233 passed, 25 skipped`; skips include unavailable Redis/database
  integrations. One earlier run hit a wall-clock fixed-minute boundary in the
  100-request registration test. Its test-only burst rate was changed to one hour so
  real password hashing cannot cross the test window; package behavior is unchanged.
- Windows PostgreSQL services and an unidentified MySQL responder are not evidence
  of disposable databases. Docker was unavailable; no dedicated Redis was established.
  The existing PostgreSQL/MariaDB workflow is pull-request-only; it could not execute
  this unpushed local candidate. A labelled, isolated Redis service job was added to
  that workflow for the Redis integration and auth-flow tests, but it is also unrun.
- The paired application tests cover only the existing consumer test suite and SQLite
  configuration/migration path. They do not exercise complete session/JWT/hybrid
  authentication, permissions/revocation, Redis-backed rates, redaction/correlation,
  existing-data production DB upgrades or a meaningful performance comparison.

These results are exploratory only and do not establish production DB migration
safety, real-database concurrency, Redis behavior or release readiness. Continue with
explicitly isolated DB/Redis services and the remaining feature/performance matrix
before consumer upgrade consideration.

## CI isolation follow-up (2026-12-21)

Database and Redis integration tests now require the supplied URL to use a loopback
host and a host port mapped from the exact Docker container named by the matching
`DID_DJCORE_DISPOSABLE_*_CONTAINER` variable. That container must carry the
`did-djcore.disposable=true` label. Database tests validate both the administrative
and target URL; Redis tests validate before clearing cache state. Unit coverage of
these guards passed (7 tests). The focused integration command skipped 19 Redis cases
because no Redis URL was supplied and 2 database cases because explicit integration
acknowledgement/service variables were absent. Do not interpret these skips as service
verification.

The PR workflow has read-only repository permissions and isolated, labelled
PostgreSQL/MariaDB/Redis service containers, but its YAML could not be parser-validated
locally (no YAML/actionlint tool) and it has not run for this unpushed candidate. The
latest exact-sdist test run passed 243 with 22 skipped; source suite evidence after the
guard changes is 240 passed/25 skipped. Artifact hashes and remaining CI gates are in
`DEVELOPMENT_HANDOFF.md`.

## Paired consumer pilot update (2026-12-21)

The same sanitized website copy was duplicated into fresh per-version folders under
ignored `.qa-artifacts-phase7/consumer-pilot-repeat`; each received a package wheel
overlay and a distinct SQLite file. No `.env`, database file, or Git metadata was
copied from either real checkout. Under published 1.1.0 and under candidate
`1.2.0rc0+phase7.local`, package identity was confirmed, `manage.py check` was clean,
fresh SQLite migrations succeeded, and `manage.py test config.tests` passed 8/8.

For existing-data rehearsal, the 1.1.0 SQLite copy received synthetic account
(email/verification and role fields), real Django password hash, pending password
setup state, and an API-key row with synthetic hash/scopes. Candidate settings opened
that exact disposable SQLite database; `migrate` reported no pending migrations and
all seeded values/hashes remained valid. This is SQLite-only and does not represent
real consumer records or a PostgreSQL/MySQL migration guarantee.

Consumer A's settings explicitly require MySQL; no dedicated disposable MySQL service
was available for the application pilot. Existing host services were not used. Thus its
fresh/upgrade DB and application test runs are blocked. The neutral package suite
covers session, JWT/API and hybrid routes; PR CI run 5 separately passed the package
PostgreSQL (1 passed, 1 other-backend case deselected), MariaDB (1 passed, 1 other-
backend case deselected), and Redis (19 passed) jobs. These are package integration
results, not application-specific consumer results.

Still not verified at consumer level: complete JWT/hybrid flows where applicable,
roles/ownership/permission matrix, forced-change and invitation lifecycle, Redis rate
limits and first-attempt windows, logging/redaction/request IDs through consumer
middleware/proxies, and controlled paired performance. Test command durations are not
reported as performance comparisons because warm-up and workload controls were not
applied. This update does not make Phase 7 complete or authorize consumer upgrades.

### Full consumer test-suite result

The website full test suite was run against both package overlays in fresh copies,
with a synthetic one-pixel `media/default-user.jpg` placed only in each QA copy because
sanitization excludes the consumer's existing media assets. The first 1.1.0 attempt
without that fixture failed exactly the existing fallback-file assertion; this was a
missing sanitized test fixture, not a package issue. After adding the same synthetic
fixture to both copies, published 1.1.0 and candidate each completed **84 tests: 83
passed, 1 skipped**. The single skip is the consumer's MySQL-only schema assertion,
which cannot run on SQLite. The candidate run also exercised session login, invitation,
activation, password reset/change, and website permission tests from the consumer's
existing test suite. Logs showed capability path segments redacted; this is observed
output, not proof of every proxy/logging integration. No consumer code was modified.

No meaningful paired performance comparison was produced. The sequential test suite
wall times were not controlled benchmarks. Consumer A remains blocked by its required
MySQL backend; no dedicated disposable database was available. Package CI results
remain separate evidence only.
