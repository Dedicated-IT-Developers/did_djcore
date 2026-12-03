# DID-DJCore configuration reference

This is the authoritative configuration reference for DID-DJCore. The
package defaults are defined in `did_djcore/config/defaults.py`; environment
variables and `.env` values override them. The longer human and AI-agent
manuals explain workflows and may repeat small examples, but new settings and
default changes must be recorded here first.

## Authentication and API limits

```text
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h

API_PUBLIC_RATE=100/min
API_AUTHENTICATED_RATE=1000/min
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min
```

`AUTH_*_RATE` values are package fixed-window budgets. The login and
registration network budgets are shared by users behind one source IP. The
identifier budgets apply to a normalized email across IPs, limiting repeated
password-guessing attempts even when the source changes. API login and
registration also pass through DRF's `API_*_RATE` throttles; configure both
layers together.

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
claim. This release candidate verified PostgreSQL with psycopg and MariaDB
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
