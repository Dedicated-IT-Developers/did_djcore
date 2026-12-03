# Hosting and upgrade checklist

This package supplies Django settings and authentication components; the
consumer project remains responsible for its process manager, web server,
database, Redis service, storage policy, and deployment secrets.

## Before a production release

1. Set `DJANGO_ENV=prod`, a unique `SECRET_KEY`, explicit `ALLOWED_HOSTS`, and
   an HTTPS `CORE_PUBLIC_ORIGIN` through the platform secret/configuration
   store. Do not commit a real `.env` file.
2. Configure a persistent non-SQLite database and run `manage.py migrate`.
   Preserve the package app label `django_project_core_settings`; inspect the
   existing migration table before upgrading an established database.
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
