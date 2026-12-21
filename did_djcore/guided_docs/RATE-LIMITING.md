# Rate limiting (unreleased 1.2.0 Phase 3)

This guide describes the working-tree additions, not published 1.1.0 artifacts.
Package metadata remains 1.1.0 until an authorized release. Keep consumer pins
unchanged until disposable integration tests and release approval are complete.

## Defaults and configuration

The existing minimal settings import remains sufficient. Configure the environment
before Django imports settings; process environment still wins over `.env`.

| Environment variable | CORE_CONFIG.CORE key | Default | Accepted values |
|---|---|---|---|
| CORE_RATE_LIMIT_WINDOW_MODE | RATE_LIMIT_WINDOW_MODE | fixed | fixed, first_attempt |
| API_RATE_LIMIT_WINDOW_MODE | API_RATE_LIMIT_WINDOW_MODE | sliding | sliding, first_attempt |

The first selector covers package `consume`/decorator budgets on **both session
and API** endpoints. The second covers DID-DJCore's DRF throttle classes only.
They are independent: opting in one layer does not alter the other. No API fixed
mode is provided; DRF historically uses a sliding request history, not epoch buckets.

`AUTH_*_RATE` accepts `count/[duration]unit`, for example `10/s`, `10/m`, `10/h`,
`10/d`, `5/10m`, `20/5m`, `100/30s`. Units are lowercase s/m/h/d (seconds, minutes,
hours, days). An omitted duration means 1. Count and duration are decimal integers;
count must be 1..2147483647 and total duration 1..31536000 seconds (365 days).
Whitespace around the expression/count separator is accepted, not inside a duration;
fractions, signs, uppercase/unknown units, zero and negative durations are rejected.
Inputs over 128 characters are rejected before numeric conversion. Errors identify
the setting and required format without echoing its value.

`API_*_RATE` and the corresponding five package DRF scopes additionally accept
legacy DRF units such as `10/sec`, `10/min`, `10/hour`, `10/day`. Legacy periods retain
DRF's first-letter interpretation (for example `minute` means m). Explicit durations
must use single-letter units: `5/10m`, **not** `5/10min`. The package adapter supports
these formats even in default sliding mode. Stock/third-party DRF throttles do not
understand explicit durations: do not give them these rates without their own adapter.

Environment rates are validated while settings are built, including effective
`build_settings(overrides=...)` rates. Later Python assignments are diagnosed by
Django checks or explicit `validate_settings(globals())`; neither contacts Redis.
`None` for a DRF scope retains its existing disabling semantics; it is not an env
rate and must not be used to remove production protection without a separate review.

## First-attempt windows

```dotenv
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
CORE_RATE_LIMIT_WINDOW_MODE=first_attempt
API_RATE_LIMIT_WINDOW_MODE=first_attempt
AUTH_LOGIN_IDENTIFIER_RATE=5/10m
```

Requires `django_redis.cache.RedisCache` with `django_redis.client.DefaultClient`
and `IGNORE_EXCEPTIONS=False`, including dev/test. There is no LocMem fallback,
no sharded/Sentinel/custom-client guarantee, and no new dependency requirement for
legacy fixed-window users. Use the existing Redis extra/full installation when
opting in. Startup configuration checks reject incompatible cache settings.

The first counted request starts a full window. A single Redis EVAL against the
primary atomically reads/creates the counter, sets its millisecond expiry, increments
it and reads remaining TTL. Concurrent workers cannot reset expiry or lose increments
within that Redis primary. After the allowance is exhausted, further attempts are
denied without extending the TTL; the counter saturates at limit+1. After expiry,
the next counted request starts a new window. Missing expiry or malformed counter
state is treated as failure, never silently repaired into a fresh allowance.

This guarantee assumes all workers share the same primary/cache prefix/secret,
Redis is not evicting limiter keys, and no administrator clears them. Use a dedicated
capacity-monitored `noeviction` Redis instance. Eviction, restart, data loss or async
failover can erase counters; Redis is not durable global admission control across
those events. Redis ACLs must allow EVAL and the script's GET/SET/INCR/PTTL commands.
No database writes or client-side locks are introduced by counting.

`Retry-After` is whole seconds, rounded up from Redis TTL, at least 1. Fixed windows
use seconds to the next epoch boundary; first-attempt windows use server TTL and do
not rely on application clocks. Outages use the full configured duration as a
conservative retry hint, not a promise that Redis will be healthy then. DRF sliding
mode retains DRF's history-based wait calculation.

## Keys, privacy and upgrade impact

- Default package fixed keys remain `core-rate:<HMAC-SHA256>:<epoch bucket>`;
  their timeout remains window+1. `10/m` and `10/1m` share that budget.
- First-attempt keys use `core-rate:fa:v1:<HMAC-SHA256>:<limit>:<seconds>`.
  Identical normalized durations share state. Changing count/duration intentionally
  starts a separate budget; changing mode also starts fresh. Coordinate deployment
  across workers to avoid simultaneous old/new budgets.
- DRF histories now use `core-throttle:v2:<HMAC-SHA256>`, replacing legacy raw
  IP/user/API-key-identifier keys. This is a privacy fix: a one-time DRF budget reset
  occurs on upgrade, even with sliding defaults. Old histories expire naturally.
  Schedule a coordinated rollout; retain the package authentication budgets and
  edge limits during it. Rollback similarly cannot share the new DRF histories.
- Django cache KEY_PREFIX/VERSION/KEY_FUNCTION still apply. Give unrelated apps
  distinct prefixes; keep worker configuration consistent. Rotating SECRET_KEY
  changes HMAC-derived keys and starts fresh budgets. Never log logical keys, raw
  identifiers, passwords, cookies, reset tokens, Redis URLs or exception payloads.

All ordinary 1.1.0 rates/default algorithms are retained. Formerly unbounded or
nonstandard parser inputs beyond the new numeric/length limits now fail startup;
replace those with a documented bounded rate before upgrading. This is not a
migration of existing Redis data or a change to database migrations.

## Endpoint coverage and shared networks

| Surface | Existing budgets (unchanged topology) |
|---|---|
| Session login / registration POST | AUTH_LOGIN_RATE / AUTH_REGISTER_RATE per IP plus separate AUTH_LOGIN_IDENTIFIER_RATE / AUTH_REGISTER_IDENTIFIER_RATE per normalized submitted identifier |
| API login / registration | Same package IP and identifier budgets, plus API_LOGIN_RATE / API_REGISTER_RATE per IP |
| Session reset request / activation resend POST | AUTH_PASSWORD_RESET_RATE / AUTH_ACTIVATION_RESEND_RATE per normalized email |
| API reset request | AUTH_PASSWORD_RESET_RATE per normalized email plus API_RESET_RATE per IP |
| API reset confirmation | API_RESET_RATE per IP |
| Session/API password change | AUTH_PASSWORD_CHANGE_RATE per user; API also has API_AUTHENTICATED_RATE |
| Initial password setup POST | AUTH_PASSWORD_RESET_RATE per invitation; session AUTH_INVITATION_NETWORK_RATE per IP; API API_PUBLIC_RATE per IP and API_RESET_RATE per invitation |
| Other API views | Configured public/authenticated DRF scopes, unless the view overrides them |

Session activation and reset-confirmation do not gain new package rate decorators
in this phase; protect exposed recovery routes at the edge. Setup GET does not
consume the POST invitation budgets. There is no package API activation-resend
route. Existing disabled-registration guards and token validation/replay protection
are unchanged. Existing CORE_ENABLE_RATE_LIMITING is a production configuration
requirement, **not** a runtime bypass switch for package auth decorators.

Identifier budgets are global across source IPs, not IP+identifier pairs. In optional
username/email mode they count the submitted normalized identifier, not a resolved
account; aliases can have separate budgets. Do not add a user lookup per request to
construct a key. Session and API login budgets have distinct existing namespaces,
so a hybrid app exposes both allowances. Rate limits are one layer, not exhaustive
account lockout or DDoS protection. Configure proxy CIDRs and retain DRF NUM_PROXIES=0
so the package's validated REMOTE_ADDR is used; never trust arbitrary X-Forwarded-For.

### School / shared office example

A lab sharing one public IP needs a larger network allowance than each identity.
These are starting examples, not measured capacity recommendations:

```dotenv
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
CORE_RATE_LIMIT_WINDOW_MODE=first_attempt
API_RATE_LIMIT_WINDOW_MODE=first_attempt
AUTH_LOGIN_RATE=120/5m
AUTH_LOGIN_IDENTIFIER_RATE=5/10m
API_LOGIN_RATE=120/5m
AUTH_INVITATION_NETWORK_RATE=120/5m
API_PUBLIC_RATE=120/5m
```

Different invited students still get separate invitation budgets. Size both network
layers for expected peaks; do not disable identifier limits to accommodate NAT.
Keep trusted admin provisioning and one-time password setup invitations in use.

### Public website example

```dotenv
CORE_RATE_LIMIT_WINDOW_MODE=fixed
API_RATE_LIMIT_WINDOW_MODE=sliding
AUTH_LOGIN_RATE=10/m
AUTH_LOGIN_IDENTIFIER_RATE=5/10m
AUTH_REGISTER_RATE=5/m
AUTH_REGISTER_IDENTIFIER_RATE=2/h
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
```

For invitation-only sites keep `AUTH_PUBLIC_REGISTRATION_ENABLED=false`. Production
still requires Redis/required-cache flags even when using fixed/sliding defaults.

## Failures, performance and verification

Production always fails closed for cache exceptions; the existing
`CORE_CONFIG.CORE.RATE_LIMIT_FAIL_CLOSED=False` Python override is supported only
outside production for package counters. No new fail-open environment flag is
introduced. DRF sliding throttles retain `fail_closed=True` (a deliberate subclass
may override it outside production); first-attempt DRF counters use the package
failure policy. Do not enable IGNORE_EXCEPTIONS to mask outages. A cache outage
returns 429, including a safe Retry-After; alert through Redis/service monitoring.

Fixed windows retain one cache add on initialization, and add+incr on subsequent
requests. First-attempt uses one EVAL round trip per budget, including TTL; no
separate TTL request. DRF sliding retains get+set on accepted requests (get on
rejection); its history updates remain non-atomic under concurrency. Select
first_attempt when strict concurrent accounting is required. API login usually
checks three budgets, not one; stops after any denial. Parsing reads already-built
settings, never `.env` per request. Bounds are validated at startup; no speculative
parser caching or broader performance optimization is included.

Maintainers run `python -m tests.benchmark_rate_limit` and record local results;
Redis results require DID_DJCORE_REDIS_URL for a **disposable** server. Run real
Redis integration tests for contention, expiry, TTL corruption and outage behavior;
LocMem/mock tests do not establish Redis concurrency safety. Service tests clear
the configured cache: never point them at shared or production Redis. See the
maintainer handoff for actual results and remaining release gates.
