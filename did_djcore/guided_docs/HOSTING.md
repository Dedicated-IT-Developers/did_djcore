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

## Proxy and private files

Only set `CORE_TRUST_PROXY=true` when the immediate proxy network is known and
set `CORE_TRUSTED_PROXY_CIDRS` to that network. The proxy must sanitize and
append forwarding headers. Never expose `CORE_PRIVATE_MEDIA_ROOT` through a
web-server alias, CDN, static root, or public bucket. Private downloads must
authenticate the caller and authorize the specific object in application
code before returning a file response.

## Platform-specific review

- cPanel: keep private media outside `public_html`, use the selected Python
  application entry point, and confirm account-level file permissions.
- Render or similar managed hosts: use a managed PostgreSQL-compatible
  database, private managed Redis, persistent storage where required, and
  platform secret variables; do not rely on an ephemeral local filesystem.
- Windows/IIS: use NTFS ACLs for private media and configure the WSGI/ASGI
  adapter explicitly; verify forwarded headers at the TLS-terminating layer.

Provider behavior, existing-database upgrades, and real Redis behavior must be
verified in a staging environment that matches the intended deployment. This
repository does not deploy or publish releases.
