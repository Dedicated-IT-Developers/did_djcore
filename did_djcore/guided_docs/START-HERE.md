# DID-DJCore 1.1.0: unified guide (under review)

Start with this guide for both authentication modes. The reference manuals remain available as README.md, README-API.md, README-SESSION.md, and README-HYBRID.md.

## Shared setup

Install `did-djcore[full]` for API and Redis, `did-djcore[api]` for API only, or `did-djcore` for session projects. Run commands from the project root; the package loads `.env` from that directory. Process environment values take precedence. Use `DJANGO_BASE_DIR` to select a different root before importing settings.

Import `from did_djcore import *` in the project settings, add project apps and configure ROOT_URLCONF, WSGI_APPLICATION, and ASGI_APPLICATION. Your project owns its custom user model and URLs. Set `AUTH_USER_MODEL`, `AUTH_ROLE_FIELD`, `AUTH_DEFAULT_ROLE`, `SECRET_KEY`, `ALLOWED_HOSTS`, and `CORE_PUBLIC_ORIGIN` in `.env`. Public role selection is disabled by default.

For production use HTTPS, a persistent database, private Redis with rate limiting enabled and required, a strong secret, SMTP, and explicit hosts. See CONFIGURATION.md for the authoritative settings reference, README.md for workflows, and HOSTING.md for deployment and upgrade checks.

## API authentication

Set `CORE_ENABLE_API=true`; install `[api]`, include `did_djcore.auth.api_urls` under `api/auth/`, and apply migrations. Use JWT access and refresh endpoints; configure a separate signing key and token lifetimes as needed. Only enable CORS for trusted separate frontend origins. See README-API.md and `examples/API-sample`.

## Session authentication

Set `CORE_ENABLE_API=false` and include `did_djcore.auth.urls` under `auth/`. Use the supplied browser login, registration and password flows; configure role redirects and CSRF protection. See README-SESSION.md and `examples/SESSION-sample`.

## Combined session and API authentication

Use both URL includes when one project serves browser sessions and bearer-token API clients. Read README-HYBRID.md for the supported boundary and CSRF/JWT guidance. The package's DRF defaults use JWT authentication, not Django session cookies.

## Public registration and invited accounts

Public registration and the session activation-resend form are enabled by default for compatibility. `AUTH_PUBLIC_REGISTRATION_ENABLED=false` hides the package's session and API registration routes; `AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED=false` hides the session resend page. These flags do not block trusted application code from using services.

For pre-created users, `did_djcore.auth.services.send_initial_password_setup()` sends a one-time password-setup invitation. The user must be inactive and have an unusable password. Completing the link sets a password and `is_active=True`; it does not set application-specific fields such as `is_email_verified`, assign roles, or apply organization policy. The consumer owns those rules. The exact session and API usage is in README-HYBRID.md.

## Run either example

Copy the example to a writable directory, install the corresponding package extras, then run `python manage.py migrate`, `python manage.py createsuperuser`, and `python manage.py runserver` from that example directory. The included `.env` values are for local development only.

## Agent instructions

Read `AI agent docs/INDEX.md` and this guide first. Read the appropriate API, session, or hybrid reference before changing authentication. Do not duplicate shared settings in consumer projects. Verify changes with migrations, system checks and application tests.

## Private files and hosting

`CORE_PRIVATE_MEDIA_ROOT` sets the private storage directory; by default it is a sibling of the project root. It must be outside MEDIA_ROOT, STATIC_ROOT and web-server document roots. `CORE_PRIVATE_MEDIA_CHECKS=false` disables diagnostics; path overlap is still rejected when private storage is instantiated. Diagnostics cannot determine web server, CDN, backup or Windows ACL exposure.

Use `django.core.files.storage.storages["private"]` explicitly; private storage provides no URL. Authenticate and authorize the user and the specific object before returning a Django FileResponse. Existing public uploads are not moved automatically.

For authorized private responses, call `did_djcore.http.mark_private_response`
to apply the configured `CORE_PRIVATE_RESPONSE_CACHE_CONTROL` policy and
`Vary: Authorization, Cookie`. Object-storage backends, bucket policies,
encryption, and presigned URL rules remain consumer-owned. The default
`private, no-store` prevents storage; a deliberate `private, max-age=N` allows
only private-cache storage until expiry, while `private, no-cache` requires
revalidation before reuse. Public and shared-cache directives are rejected.

On Linux use a directory outside document roots, restrict its owner and ACLs (typically 0700 for directories and 0600 for files), and review Nginx/Apache aliases and backups. On Windows/IIS put it outside the website root and restrict NTFS ACLs to the application identity and administrators. On cPanel place it outside public_html and verify account isolation. For containers use a restricted persistent volume. For cloud buckets use a separate private storage backend and policy. Filesystem permissions and server configuration remain the deployer's responsibility.

## Development changes: shared networks

`AUTH_LOGIN_RATE` and `AUTH_REGISTER_RATE` are network budgets. `AUTH_LOGIN_IDENTIFIER_RATE` and `AUTH_REGISTER_IDENTIFIER_RATE` apply separately to a normalized email across IPs. Cache keys use a keyed digest. API endpoints also apply `API_LOGIN_RATE` and `API_REGISTER_RATE`, so set both layers appropriately for the expected shared network. The restrictive default and optional 100-user classroom profile are documented in `CONFIGURATION.md`; the classroom profile is not a capacity guarantee. Existing `.env` values override the defaults. Local Redis concurrency, cross-IP limits, and full request flows are covered by the repository tests; verify provider-specific Redis behavior in staging.
