# DID-DJCore 1.0.0: unified guide

Start with this guide for both authentication modes. The reference manuals remain available as README.md, README-API.md, and README-SESSION.md.

## Shared setup

Install `did-djcore[full]` for API and Redis, `did-djcore[api]` for API only, or `did-djcore` for session projects. Run commands from the project root; the package loads `.env` from that directory. Process environment values take precedence. Use `DJANGO_BASE_DIR` to select a different root before importing settings.

Import `from did_djcore import *` in the project settings, add project apps and configure ROOT_URLCONF, WSGI_APPLICATION, and ASGI_APPLICATION. Your project owns its custom user model and URLs. Set `AUTH_USER_MODEL`, `AUTH_ROLE_FIELD`, `AUTH_DEFAULT_ROLE`, `SECRET_KEY`, `ALLOWED_HOSTS`, and `CORE_PUBLIC_ORIGIN` in `.env`. Public role selection is disabled by default.

For production use HTTPS, a persistent database, private Redis with rate limiting enabled and required, a strong secret, SMTP, and explicit hosts. See README.md for the full configuration reference.

## API authentication

Set `CORE_ENABLE_API=true`; install `[api]`, include `did_djcore.auth.api_urls` under `api/auth/`, and apply migrations. Use JWT access and refresh endpoints; configure a separate signing key and token lifetimes as needed. Only enable CORS for trusted separate frontend origins. See README-API.md and `examples/API-sample`.

## Session authentication

Set `CORE_ENABLE_API=false` and include `did_djcore.auth.urls` under `auth/`. Use the supplied browser login, registration and password flows; configure role redirects and CSRF protection. See README-SESSION.md and `examples/SESSION-sample`.

## Run either example

Copy the example to a writable directory, install the corresponding package extras, then run `python manage.py migrate`, `python manage.py createsuperuser`, and `python manage.py runserver` from that example directory. The included `.env` values are for local development only.

## Agent instructions

Read `AI agent docs/INDEX.md` and this guide first. Read the appropriate API or session reference before changing authentication. Do not duplicate shared settings in consumer projects. Verify changes with migrations, system checks and application tests.
