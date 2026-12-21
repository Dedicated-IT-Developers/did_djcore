# DID-DJCore configuration reference

This is the authoritative configuration reference for DID-DJCore. The
package defaults are defined in `did_djcore/config/defaults.py`; environment
variables and `.env` values override them. The longer human and AI-agent
manuals explain workflows and may repeat small examples, but new settings and
default changes must be recorded here first.

## Environment variable matrix

This matrix follows the effective defaults in `settings/builder.py` and
`config/defaults.py`. Boolean values accept `true`, `1`, `yes`, or `on` and
their false equivalents, case-insensitively. Comma-separated values are
trimmed; empty values mean an empty list. Process environment values override
`.env`. Set `DJANGO_BASE_DIR` before importing settings when the project root
is not the current working directory.

| Variable | Default | Accepted values / prerequisite | Behavior |
| --- | --- | --- | --- |
| `DJANGO_ENV` | `dev` | `dev`, `test`, `prod` | `prod` enables production validation. |
| `DJANGO_BASE_DIR` | current directory | existing path | Selects the project root and `.env`. |
| `SECRET_KEY` | generated in dev/test | non-empty secret in production | Production fails if absent or insecure. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` in dev; empty in prod | comma-separated hosts | Production requires explicit exact hosts by default. |
| `CORE_REQUIRE_EXACT_HOSTS` | `true` in prod, else `false` | boolean | Rejects wildcard/ambiguous production hosts. |
| `CORE_PUBLIC_ORIGIN` | `http://localhost` | absolute HTTP(S) URL | Production requires HTTPS; used for auth links. |
| `DB_ENGINE` | SQLite | Django backend path | Explicit `DB_*` values override `DATABASE_URL`. |
| `DATABASE_URL` | unset | SQLite, PostgreSQL, or MySQL URL | Base connection; explicit `DB_*` values win per component. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | SQLite `db.sqlite3`; others unset | strings | Override matching URL components. |
| `DB_CONN_MAX_AGE` | `0` dev/test; `60` prod | non-negative seconds | Django connection reuse. |
| `DB_SSLMODE` | unset | PostgreSQL libpq mode | PostgreSQL TLS/SSL option; needs a compatible driver. |
| `DB_SSL_CA`, `DB_SSL_CERT`, `DB_SSL_KEY` | unset | filesystem paths | MySQL/MariaDB TLS options; keep files out of source control. |
| `DB_CHARSET`, `DB_CONNECT_TIMEOUT` | unset | driver value / seconds | MySQL charset and DB connection timeout. |
| `CORE_ENABLE_REDIS` | `false` | boolean | Enables shared Redis cache configuration. |
| `CORE_REDIS_REQUIRED` | `false` dev; production policy | boolean | Fail closed when required Redis is unavailable. |
| `REDIS_URL` | `redis://127.0.0.1:6379/1` | `redis://` or `rediss://` URL | Local Redis is for development; production needs private authenticated Redis. |
| `REDIS_KEY_PREFIX` | `did-djcore` | non-empty string | Separates package keys in a shared Redis DB. |
| `REDIS_SOCKET_CONNECT_TIMEOUT`, `REDIS_SOCKET_TIMEOUT` | `5` | positive seconds | Bounds Redis connection and operation waits. |
| `REDIS_HEALTH_CHECK_INTERVAL` | `30` | non-negative seconds | Redis connection health-check interval. |
| `CORE_ENABLE_RATE_LIMITING` | `true` | boolean | Enables package authentication limits. |
| `CORE_ENABLE_API`, `CORE_ENABLE_API_KEYS`, `CORE_ENABLE_CORS` | `false` | boolean | Opt-in integrations; API/CORS also need dependencies and consumer URL integration. |
| `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` | empty | comma-separated exact origins | CORS needs `CORE_ENABLE_CORS=true`; production origins should be HTTPS. |
| `CORE_CORS_ALLOW_CREDENTIALS` | `false` | boolean | Only enable with an exact origin allow-list. |
| `CORE_TRUST_PROXY` | `false` | boolean | Only enable with exact `CORE_TRUSTED_PROXY_CIDRS`. |
| `CORE_TRUSTED_PROXY_CIDRS` | empty | comma-separated CIDRs | Immediate trusted proxy peers. |
| `CORE_PERMISSIONS_POLICY` | `camera=(), microphone=(), geolocation=(), payment=(), usb=()` | Permissions-Policy value | Header emitted by security middleware. |
| `CORE_PRIVATE_RESPONSE_CACHE_CONTROL` | `private, no-store` | private/no-store policy; public and s-maxage rejected | Authorized private-response caching only; not object authorization. |
| `MAX_UPLOAD_BYTES`, `MAX_MEMORY_UPLOAD_BYTES` | `10485760` | positive bytes | Request and in-memory upload limits. |
| `MAX_UPLOAD_FIELDS`, `MAX_UPLOAD_FILES` | `1000`, `100` | positive integers | Multipart field and file-count limits. |
| `SESSION_COOKIE_AGE`, `CSRF_COOKIE_AGE` | `1209600`, `31449600` | positive seconds | Session and CSRF cookie lifetimes. |
| `SESSION_EXPIRE_AT_BROWSER_CLOSE`, `SESSION_SAVE_EVERY_REQUEST` | `false`, `false` | boolean | Django session behavior. |
| `SESSION_COOKIE_SAMESITE`, `CSRF_COOKIE_SAMESITE` | `Lax` | `Lax`, `Strict`, `None` | `None` requires an HTTPS cross-site design. |
| `AUTH_USER_MODEL`, `AUTH_ROLE_FIELD`, `AUTH_DEFAULT_ROLE` | `users.CustomUser`, `role`, `user` | consumer model/field strings | Consumer-owned user model and role policy. |
| `ALLOW_ROLE_ON_REGISTRATION` | `false` | boolean | Public role selection is disabled unless explicitly enabled. |
| `ROLES_ON_REGISTRATION` | empty | comma-separated unprivileged roles | Requires matching model choices; never expose privileged roles. |
| `AUTH_DENY_BEHAVIOR` | `redirect` | `redirect` or `forbidden` | Session denial behavior. |
| `AUTH_VERIFY_HOURS` | `24` | positive hours | Activation and initial-password invitation token window. |
| `AUTH_PUBLIC_REGISTRATION_ENABLED` | `true` | boolean | Enables package session and API public registration routes; `false` returns 404. Does not disable trusted server-side service calls. |
| `AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` | `true` | boolean | Enables only the package session activation-resend form; `false` returns 404 there. It does not gate application-defined endpoints. No package API resend route is provided; API/hybrid consumers must implement and secure their own endpoint. |
| `AUTH_INVITATION_NETWORK_RATE` | `100/m` | package rate (`N/m`, `N/10m`; default fixed window) | Session initial-password setup budget shared by one client IP. The API additionally applies `API_PUBLIC_RATE` by IP. |
| `AUTH_RESET_SECONDS` | `3600` | positive seconds | Password-reset token window. |
| `PASSWORD_MIN_LENGTH` | `12` | positive integer | Consumer password minimum. |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS`, `JWT_ALGORITHM` | `15`, `1`, `HS256` | positive values / supported algorithm | JWT lifetimes and signing algorithm. |
| `JWT_SIGNING_KEY` | `SECRET_KEY` | secret | Optional separate JWT secret. |
| `CORE_PRIVATE_MEDIA_ROOT` | sibling `<project>_private_media` | filesystem path | Private storage boundary. |
| `CORE_PRIVATE_MEDIA_CHECKS` | `true` | boolean | Enables path-overlap diagnostics. |
| `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL` | `/auth/login/`, `/dashboard/`, `/auth/login/` | URL paths | Consumer may override after package import. |
| `EMAIL_BACKEND` | console dev/test; SMTP prod | Django backend path | Production SMTP requires `EMAIL_HOST`. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USER`, `EMAIL_PASSWORD` | empty, `587`, empty, empty | backend-specific | Keep credentials in a secret manager; `EMAIL_PASS` is a legacy alias. |
| `EMAIL_USE_TLS`, `EMAIL_USE_SSL`, `EMAIL_TIMEOUT` | `true`, `false`, `10` | boolean / seconds | SMTP transport; TLS and SSL are mutually exclusive. |
| `DEFAULT_FROM_EMAIL` | `EMAIL_USER` or `webmaster@localhost` | email address | Package mail sender. |

Feature flags that determine installed apps, middleware, or DRF classes must
be set before importing the package. Settings assigned directly by the
consumer after import can override the built result.

## Authentication and API limits

```text
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h
AUTH_INVITATION_NETWORK_RATE=100/m

API_PUBLIC_RATE=100/min
API_AUTHENTICATED_RATE=1000/min
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min
```

`AUTH_*_RATE` values are package budgets, using fixed windows by default. The login and
registration network budgets are shared by users behind one source IP. The
identifier budgets apply to a normalized email across IPs, limiting repeated
password-guessing attempts even when the source changes. API login and
registration also pass through DRF's `API_*_RATE` throttles; configure both
layers together. Password-reset requests are keyed by normalized email. Initial
password setup uses the same `AUTH_PASSWORD_RESET_RATE` budget per signed
invitation; its API endpoint also applies the DRF `API_RESET_RATE` per
invitation. Initial-password setup also has a `100/m` default per-IP session
budget and the API uses `API_PUBLIC_RATE` (default `100/min`) per IP. The
per-invitation budgets let different invited users complete setup behind the
same network up to the configured network budget. Tune both budgets to the
expected traffic and rate-limit capacity of the deployment.

## Secure production starting profile

```text
DJANGO_ENV=prod
CORE_ENABLE_RATE_LIMITING=true
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
```

Use a strong `SECRET_KEY`, explicit `ALLOWED_HOSTS`, an HTTPS
`CORE_PUBLIC_ORIGIN`, a persistent non-SQLite database, private authenticated
Redis, and SMTP settings. Keep API keys disabled unless needed:

```text
CORE_ENABLE_API=false
CORE_ENABLE_API_KEYS=false
CORE_ENABLE_CORS=false
CORE_TRUST_PROXY=false
```

When enabling API keys, use explicit scope permissions on each consumer view;
keys are server credentials, not browser credentials. When enabling a trusted
proxy, configure only the immediate proxy CIDRs and ensure the proxy
sanitizes forwarding headers.

See `HOSTING.md` for deployment and upgrade checks. Provider deployments,
provider Redis topology/TLS, and deployment-specific proxy, storage, ACL,
backup, CDN, and CORS behavior require staging verification.

## Database connections

`DATABASE_URL` is supported for SQLite, PostgreSQL, and MySQL URLs. It is the
base connection when present; explicit `DB_ENGINE`, `DB_NAME`, `DB_USER`,
`DB_PASSWORD`, `DB_HOST`, and `DB_PORT` values override the corresponding URL
components. `DB_CONN_MAX_AGE` controls connection reuse. PostgreSQL accepts
`DB_SSLMODE` and MySQL accepts `DB_SSL_CA`, `DB_SSL_CERT`, `DB_SSL_KEY`, and
`DB_CHARSET`; both support `DB_CONNECT_TIMEOUT`. The package does not install
database drivers. For production PostgreSQL install `psycopg`/`psycopg[binary]`;
for Django's MySQL/MariaDB backend install `mysqlclient`, which supplies the
`MySQLdb` module. PyMySQL is used only by the disposable test through a
temporary consumer-local compatibility shim and is not the production-driver
claim. Prior disposable package checks verified PostgreSQL with psycopg and MariaDB
with PyMySQL; `mysqlclient` could not build in the test environment because
native MariaDB/MySQL development libraries and pkg-config entries were absent.
Provider TLS compatibility still requires testing in the target environment.

## Redis connections

Redis-backed limits use `REDIS_URL`, `REDIS_KEY_PREFIX`,
`REDIS_SOCKET_CONNECT_TIMEOUT`, `REDIS_SOCKET_TIMEOUT`, and
`REDIS_HEALTH_CHECK_INTERVAL`. Production requires
`CORE_ENABLE_REDIS=true` and `CORE_REDIS_REQUIRED=true`; configure TLS and
credentials in the provider URL/secret store. The prefix prevents collisions
when a Redis database is shared, while timeouts prevent a stalled cache from
holding application workers indefinitely.

## Security, sessions, and uploads

`CORE_PERMISSIONS_POLICY` controls the emitted `Permissions-Policy` header.
Use `mark_private_response(response)` for authorized private downloads; its
`Cache-Control` value is configured with
`CORE_PRIVATE_RESPONSE_CACHE_CONTROL` and defaults to `private, no-store`.
The helper rejects `public` and `s-maxage` directives and requires a private
or non-storing directive. `private, no-store` prevents storage; `private,
max-age=30` permits only a private cache to store the response for 30 seconds;
`private, no-cache` permits private storage but requires revalidation before
reuse. The helper does not authorize the object or replace application-owned
access checks.

Global request limits are configurable with `MAX_UPLOAD_BYTES`,
`MAX_MEMORY_UPLOAD_BYTES`, `MAX_UPLOAD_FIELDS`, and `MAX_UPLOAD_FILES`.
Applications must still validate content type, extension, ownership, and
storage destination. Session behavior is configurable with `SESSION_COOKIE_AGE`,
`SESSION_EXPIRE_AT_BROWSER_CLOSE`, `SESSION_SAVE_EVERY_REQUEST`,
`CSRF_COOKIE_AGE`, `SESSION_COOKIE_SAMESITE`, and `CSRF_COOKIE_SAMESITE`.
The default hasher list prefers Argon2/PBKDF2 while retaining
`PBKDF2SHA1PasswordHasher` for reading legacy consumer rows during upgrades.

Production requires a non-empty secret, HTTPS public origin, explicit host
names, and—by default—exact `ALLOWED_HOSTS` entries. Set
`CORE_REQUIRE_EXACT_HOSTS=false` only after reviewing a deliberate wildcard
boundary.

## Integration boundaries

`CORE_PRIVATE_MEDIA_ROOT` is a filesystem storage boundary outside public and
static roots. Object storage (S3-compatible or otherwise) is consumer-owned:
configure its private backend, bucket policy, credentials, encryption, and
presigned-download policy in the consumer; keep authorization in application
code and do not expose the bucket publicly.

PWA manifests, service workers, push notifications, and WebSockets are also
consumer-owned integrations. The package supplies secure headers, CORS/CSRF
configuration, and WSGI/ASGI entry-point guidance; it does not provide a PWA
or WebSocket protocol/server. For WebSockets, use an ASGI-capable consumer
stack and explicitly review origin authentication and proxy upgrade rules.

## Optional classroom/shared-network profile

The restrictive defaults above intentionally stop a single shared IP after a
small number of attempts. For a controlled classroom, office onboarding, or
exam lab that must admit 100 distinct users within one minute, a deployment
owner may use this separate profile:

```text
AUTH_LOGIN_RATE=120/m
AUTH_REGISTER_RATE=120/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
API_LOGIN_RATE=120/min
API_REGISTER_RATE=120/min
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
```

The 120-per-minute network budgets provide 20% headroom for 100 users in one
fixed window. The profile assumes one request per user, valid credentials or
valid registration data, a trusted shared network, and a reachable shared
Redis service across every worker. It does not raise the per-identifier
budgets: repeated attempts against one email remain limited across IPs.

This profile increases the burst an attacker can send through one IP and can
increase resource use from automated registration or password guessing. Use
it only for a known deployment, retain identifier limits, monitor Redis and
application capacity, and tune the values to the actual traffic and abuse
model. The repository's classroom test proves local behavior; it is not a
capacity guarantee for a provider deployment.

## Effective overrides and Phase 1 validation

See [FOUNDATION.md](FOUNDATION.md) for AUTH_ROLE_REDIRECTS syntax and precedence, CORE_OVERRIDES scope, production secret migration and supported public APIs.

## Opt-in authentication extensions (unreleased Phase 2)

See [AUTH-EXTENSIONS.md](AUTH-EXTENSIONS.md) for CORE_REGISTRATION_FORM,
CORE_PASSWORD_TRANSACTION_HOOKS, CORE_PASSWORD_COMMIT_HOOKS and
CORE_AUTH_LOGIN_MODE. Defaults remain email login and no extensions. Session
extra fields use registration- prefixes; API uses registration_fields JSON.
Callbacks receive only event IDs, user IDs, operation and database alias.
No general forced-password-change or broad revocation service is included.

## Unreleased Phase 3 configuration additions

| Environment variable | Default | Values / behavior |
|---|---|---|
| CORE_RATE_LIMIT_WINDOW_MODE | fixed | fixed or first_attempt; package counters in session and API flows |
| API_RATE_LIMIT_WINDOW_MODE | sliding | sliding or first_attempt; DID-DJCore DRF throttles only |

Explicit durations such as `5/10m`, `20/5m`, `100/30s` are supported by package
AUTH rates and package API throttle rates. Count: 1..2147483647; duration: 1s..365d.
Legacy API `10/min` remains supported. First-attempt mode requires django-redis
DefaultClient with exceptions enabled, normally CORE_ENABLE_REDIS=true and
CORE_REDIS_REQUIRED=true. No new fail-open env setting is provided.
See [Rate limiting](RATE-LIMITING.md) for startup/override checks, exact syntax,
Retry-After, namespace/privacy compatibility and school/public-site examples.

## Unreleased Phase 4 lifecycle

See [Account lifecycle](LIFECYCLE.md) for CORE_ACCOUNT_LIFECYCLE_ENABLED (false),
CORE_PASSWORD_CHANGE_FIELD (empty), transactional restriction clearing, supported
authentication classes, destructive credential revocation and recovery. Existing
activation/setup links must be reissued when opting in. No package migration.


## Phase 5 logging and correlation (unreleased)

See [logging and observability](LOGGING.md) for CORE_LOG_FORMAT (text default),
CORE_REQUEST_ID_ENABLED (false), CORE_RATE_LIMIT_LOG_EVENTS (false), and optional
CORE_LOG_FILE / CORE_LOG_MAX_BYTES / CORE_LOG_BACKUP_COUNT. Existing console/security
JSON defaults remain. Correlation runs before proxy normalization; never trust
forwarded client IDs unless the trusted upstream overwrites them. File rotation is
single-process only. Package audit is best effort, credential-redacted and does not
write an audit database. Health endpoints and durable DB audit storage are deferred.


See [performance methodology](PERFORMANCE.md) before tuning. No security-state cache,
new consumer setting or reduced hashing/rate-limit/audit guarantee is introduced.
