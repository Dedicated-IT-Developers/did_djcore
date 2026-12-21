# Hosting and upgrade checklist

This package supplies Django settings and authentication components; the
consumer project remains responsible for its process manager, web server,
database, Redis service, storage policy, and deployment secrets.

## Redis and WebSocket dependency boundaries

The package `[redis]` extra installs `django-redis` for Django cache-backed
rate limiting and cache configuration. It does not install Django Channels or
`channels-redis`, and `django-redis` cannot replace a Channels channel-layer
backend. If a consumer uses WebSockets, install and configure `channels` and
`channels-redis` in that consumer, use an ASGI server, and verify origin
authentication, proxy upgrade handling, and Redis capacity separately. The
package's Redis limiter and a consumer's Channels layer may share a Redis
service only after the consumer has reviewed key namespaces, capacity,
timeouts, and failure behavior.

## Before a production release

1. Set `DJANGO_ENV=prod`, a unique `SECRET_KEY`, explicit `ALLOWED_HOSTS`, and
   an HTTPS `CORE_PUBLIC_ORIGIN` through the platform secret/configuration
   store. Do not commit a real `.env` file.
2. Configure a persistent non-SQLite database and run `manage.py migrate`.
   Preserve the package app label `django_project_core_settings`; inspect the
   existing migration table before upgrading an established database.
   Install the database driver in the consumer: `psycopg`/`psycopg[binary]`
   for PostgreSQL or `mysqlclient` for Django's MySQL/MariaDB backend. The
   package does not install database drivers; PyMySQL is only a disposable-test
   shim, not the production driver recommendation.
3. Enable `CORE_ENABLE_RATE_LIMITING=true`, `CORE_ENABLE_REDIS=true`, and
   `CORE_REDIS_REQUIRED=true` with a private authenticated `REDIS_URL`.
   Verify Redis connectivity and concurrent limiter behavior from the actual
   web workers.
4. Configure SMTP using the existing `EMAIL_*` environment variable names.
   The package emits Django 6.1 `MAILERS` settings internally; do not add
   deprecated `EMAIL_*` Django setting names in a project override.
5. Run `manage.py check --deploy`, `manage.py migrate --check`, and
   `manage.py collectstatic --noinput`. Use WSGI or ASGI according to the
   consumer project's server and ensure the server imports its configured
   entry point.

## Shared-network security profile

For an office, school, or mobile-carrier network, start with both the package
and DRF budgets enabled rather than raising only one layer:

```text
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_LOGIN_IDENTIFIER_RATE=20/m
AUTH_REGISTER_IDENTIFIER_RATE=5/h
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
```

The network budgets are shared by every user behind the source IP; the
identifier budgets continue to limit repeated attempts for one normalized
email across different IPs. Tune both network layers together for a known
high-volume network, keep identifier limits in place, and verify the effective
limits from every web worker using the production cache service.

For a controlled classroom or office onboarding burst of 100 distinct users
within one minute, see `CONFIGURATION.md` for the optional 120-per-minute
network/DRF profile. It assumes one valid request per user and 20% headroom;
it is not a general production default. Higher network limits increase the
blast radius of one-IP abuse and registration floods, so retain the
cross-IP identifier budgets, require shared Redis, and tune using deployment
capacity and abuse data.

## Proxy and private files

Only set `CORE_TRUST_PROXY=true` when the immediate proxy network is known and
set `CORE_TRUSTED_PROXY_CIDRS` to that network. The proxy must sanitize and
append forwarding headers. Never expose `CORE_PRIVATE_MEDIA_ROOT` through a
web-server alias, CDN, static root, or public bucket. Private downloads must
authenticate the caller and authorize the specific object in application
code before returning a file response.

## Platform-specific review

- Linux/Nginx: run the ASGI/WSGI entry point behind TLS, forward only
  sanitized host/proto/client headers, keep private media outside the Nginx
  document root, and configure a systemd/process-manager restart policy.
- cPanel: keep private media outside `public_html`, use the selected Python
  application entry point, and confirm account-level file permissions.
- Render or similar managed hosts: use a managed PostgreSQL-compatible
  database, private managed Redis, persistent storage where required, and
  platform secret variables; do not rely on an ephemeral local filesystem.
- Windows/IIS: use NTFS ACLs for private media and configure the WSGI/ASGI
  adapter explicitly; verify forwarded headers at the TLS-terminating layer.
- Docker: inject secrets and `DATABASE_URL`/`REDIS_URL` at runtime, use a
  persistent volume for required media, run migrations as a controlled release
  step, and place TLS/proxy/header handling at the intended edge. Never bake
  secrets or production database files into an image.

Provider behavior, existing-database upgrades, and real Redis behavior must be
verified in a staging environment that matches the intended deployment. This
repository does not deploy or publish releases.

## Disposable PostgreSQL/MySQL migration tests

The repository includes opt-in tests in
`tests/test_disposable_database_migration.py`. They refuse non-local hosts and
run only when `DID_DJCORE_RUN_DB_INTEGRATION=1` and
`DID_DJCORE_DISPOSABLE_DB_ACK=I-ACKNOWLEDGE-DISPOSABLE-DB` are set. Each test
creates a uniquely named database through the supplied local admin URL, runs
the old-package API consumer and the current package against that same
database, verifies users/password hashes/migration records/package tables and
API login, then drops only its generated database in `finally`.

Each database case then runs the invitation-consumption concurrency check on
the same generated database. Two workers race with one signed invitation; the
assertions require exactly one success, an active user with the submitted
password, a consumed invitation row, and exactly one matching success audit
event. Thus `-k postgres` and `-k mysql` each run both the legacy-consumer
upgrade and invitation race for that engine. Prerequisites are a local Docker
daemon, the `origin/main` ref (`git fetch origin main`), API/dev test
dependencies (`.venv/bin/python -m pip install -e '.[api,dev]'`), and the
database-specific driver shown below. Use only these newly created labeled
containers and test-only credentials. The test rejects non-local database
URLs and drops only its uniquely generated database.

Example local PostgreSQL run (never point this at a production host):

```sh
docker run --rm --name did-djcore-postgres-it \
  --label did-djcore.disposable=true \
  -e POSTGRES_PASSWORD=local-only-password \
  -p 127.0.0.1:55432:5432 -d postgres:16
until docker exec did-djcore-postgres-it pg_isready -U postgres >/dev/null; do sleep 1; done
.venv/bin/python -m pip install 'psycopg[binary]'
DID_DJCORE_RUN_DB_INTEGRATION=1 \
DID_DJCORE_DISPOSABLE_DB_ACK=I-ACKNOWLEDGE-DISPOSABLE-DB \
DID_DJCORE_DISPOSABLE_POSTGRES_CONTAINER=did-djcore-postgres-it \
DID_DJCORE_POSTGRES_ADMIN_URL=postgresql://postgres:local-only-password@127.0.0.1:55432/postgres \
  .venv/bin/python -m pytest -q tests/test_disposable_database_migration.py -k postgres
docker rm -f did-djcore-postgres-it
```

Example local MariaDB run:

```sh
docker run --rm --name did-djcore-mariadb-it \
  --label did-djcore.disposable=true \
  -e MARIADB_ROOT_PASSWORD=local-only-password \
  -e MARIADB_ROOT_HOST=% \
  -p 127.0.0.1:43306:3306 -d mariadb:11
until docker exec did-djcore-mariadb-it mariadb -h127.0.0.1 -uroot -plocal-only-password -e 'SELECT 1' >/dev/null 2>&1; do sleep 1; done
.venv/bin/python -m pip install PyMySQL
DID_DJCORE_RUN_DB_INTEGRATION=1 \
DID_DJCORE_DISPOSABLE_DB_ACK=I-ACKNOWLEDGE-DISPOSABLE-DB \
DID_DJCORE_DISPOSABLE_MYSQL_CONTAINER=did-djcore-mariadb-it \
DID_DJCORE_MYSQL_ADMIN_URL=mysql://root:local-only-password@127.0.0.1:43306/ \
  .venv/bin/python -m pytest -q tests/test_disposable_database_migration.py -k mysql
docker rm -f did-djcore-mariadb-it
```

### GitHub Actions runner

[The repository workflow](https://github.com/Dedicated-IT-Developers/did_djcore/blob/work/.github/workflows/disposable-db-integration.yml)
runs the same opt-in tests for pull requests targeting `main`. It provisions separate ephemeral
`postgres:16.16` and `mariadb:11.8.10` services, uses test-only credentials and
dynamic host ports, pins the GitHub actions and database drivers, and passes
the generated service-container ID to the disposable-container label check.
No repository secrets or external database URLs are needed. Each job runs the
same `-k postgres` or `-k mysql` command shown above; Actions removes the
service container when the job ends. Review the job logs for the exact server
version and pytest summary. These CI checks do not verify provider hosting,
production credentials, production database migrations, or the production
`mysqlclient` driver path.

If a command is interrupted, verify and remove only the named disposable
container. The test itself drops its generated database; it never drops a
database named by the caller.

## Unreleased Phase 3 Redis operations

See [Rate limiting](RATE-LIMITING.md) for atomic first-attempt windows, namespace
rollout and accepted durations. Deploy a capacity-monitored, non-evicting Redis
primary shared by workers; require DefaultClient and IGNORE_EXCEPTIONS=False.
Allow EVAL/GET/SET/INCR/PTTL in the Redis ACL. Configure socket timeouts and alert
on failures; do not disable rate limits to hide an outage. Redis failover/restart
can lose counters; durable global admission guarantees are outside this feature.
The existing fixed/sliding defaults and their operation counts remain documented.
Test with disposable Redis only: integration tests clear their configured cache.


## Phase 5 logging and correlation (unreleased)

See [logging and observability](LOGGING.md) for CORE_LOG_FORMAT (text default),
CORE_REQUEST_ID_ENABLED (false), CORE_RATE_LIMIT_LOG_EVENTS (false), and optional
CORE_LOG_FILE / CORE_LOG_MAX_BYTES / CORE_LOG_BACKUP_COUNT. Existing console/security
JSON defaults remain. Correlation runs before proxy normalization; never trust
forwarded client IDs unless the trusted upstream overwrites them. File rotation is
single-process only. Package audit is best effort, credential-redacted and does not
write an audit database. Health endpoints and durable DB audit storage are deferred.
