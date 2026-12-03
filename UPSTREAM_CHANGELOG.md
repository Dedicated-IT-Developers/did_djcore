# Changelog

## 1.0.3

- Fixed redirect bugs in Session-based authentication flows, including stale
  post-login redirect handling, incorrect `next` URL resolution, and broken
  return paths after sign-in and sign-out.

## 1.0.2

- Added directive-scoped, additive CSP source extensions for projects that need
  approved CDNs, APIs, fonts, images, frames, or WebSocket endpoints without
  replacing the package security baseline.
- Added documented activation resend support: POST-only generic public response,
  `AUTH_ACTIVATION_RESEND_RATE=3/h`, audit-safe handling, and no API resend route.

## 1.0.1

- **Breaking dependency correction:** the API and full extras now require
  Django REST framework 3.18.x, the first supported DRF series for Django
  6.1. Earlier 3.17.x installations fail during API import because they use a
  Django cache helper removed by Django 6.1.
- The production reference now pins its PostgreSQL driver to
  `psycopg[binary]` 3.2.x so its documented installation can run database
  checks and migrations.
- Documentation now records the supported Python, Django, DRF, SimpleJWT, and
  django-redis compatibility matrix.
- Upgrade API projects with `python -m pip install --upgrade
  "django-project-core-settings[api]"`; no database migration is introduced by
  this release.

## 1.0.0

- Clean-room consolidation of the supplied settings and authentication packages.
- Automatic `dev` / `prod` / `test` selection.
- Optional API, CORS, and Redis dependencies.
- Django 6.1 built-in CSP.
- Argon2-first password hashing.
- Signed activation tokens without a custom activation timestamp field.
- Generic password reset behavior.
- Role assignment removed from public registration.
- Framework-native cache rate limiting.
- Minimal project settings.
- Security hardening: atomic shared-cache session rate limiting and POST-only,
  CSRF-protected browser logout.
- JWT refresh rotation, refresh-token ownership checks, and credential
  revocation after password reset or password change.
- **Breaking production requirements:** Redis/shared cache is required for
  authentication rate limiting, and an explicit persistent non-SQLite database
  configuration is required.
- **Breaking configuration changes:** replace `AUTH_RESET_RATE` with
  `AUTH_PASSWORD_RESET_RATE` and `AUTH_CHANGE_PASSWORD_RATE` with
  `AUTH_PASSWORD_CHANGE_RATE`; the old names are not aliases. The unsupported
  `ADMIN_IP_ALLOWLIST` setting has been removed—enforce administrative network
  restrictions in the host project or proxy.
- Migration: update browser logout controls to submit a CSRF-token POST to
  `/auth/logout/`, run Django migrations including SimpleJWT blacklist
  migrations for API projects, and verify Redis/database deployment settings
  before rollout.
