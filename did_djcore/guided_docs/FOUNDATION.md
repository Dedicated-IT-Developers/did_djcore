# Configuration foundation: working-tree supplement

This supplement describes the unreleased 1.2.0 configuration candidate built on
the published DID-DJCore 1.1.0 baseline. Package metadata remains 1.1.0; use the
docs shipped with your installed artifact, not a different checkout. Version 1.2.0
has not been released.

## Audience and smallest consumer setup

Consumers start at [START-HERE.md](START-HERE.md), then
[CONFIGURATION.md](CONFIGURATION.md) and the session/API/hybrid guide.
Package maintainers use repository docs/MAINTAINERS.md and root AGENTS.md instead.
Do not copy the maintainer instructions into consumers; use [AGENTS.md](AGENTS.md).

Install did-djcore for sessions; add [api] for JWT and [redis] for production
shared limits, or [full] for both. Database drivers are separate. A minimal
consumer settings module, with AUTH_USER_MODEL configured before import:

```python
from did_djcore import *

INSTALLED_APPS = [*INSTALLED_APPS, 'users']
ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'
```

Create the consumer user model and URL includes before migrating. The default
AUTH_USER_MODEL is users.CustomUser. The sample projects are runnable starting
points, not instructions to replace an existing consumer's user model.

## Profiles and precedence

DJANGO_ENV defaults to dev. local and development alias dev (DEBUG=True);
production aliases prod; testing aliases test. prod/test have DEBUG=False.
There is no separate local, staging or layered env-file profile. Runtime profile
selection is cached at import: restart the process to change it.

One .env is read from DJANGO_BASE_DIR, otherwise the current working directory.
Set DJANGO_BASE_DIR in the process environment before import. Process variables
win over .env even when empty; individual parser helpers treat empty as missing
and use their defaults. There is no repeated .env read on requests.

Settings order: builder defaults/environment; legacy builder-module
CORE_OVERRIDES; explicit build_settings(overrides) mapping; consumer assignments.
Mappings deep-merge; lists/scalars replace. A variable named CORE_OVERRIDES in
consumer settings is NOT automatically read by the package. Preferred explicit API:

```python
from did_djcore.settings.builder import build_settings

globals().update(build_settings({'TIME_ZONE': 'Asia/Manila'}))
# Add consumer apps and entry points, then optionally validate final values:
from did_djcore.config.validation import validate_settings
configuration_warnings = validate_settings(globals())
```

Importing any package submodule first imports did_djcore and builds baseline
settings. Therefore required prod environment must be valid BEFORE this import;
overrides cannot rescue missing required environment. Feature flags must also
be set before import. Changing CORE_CONFIG flags does not regenerate middleware,
apps or SIMPLE_JWT. configure(overrides) rebuilds and mutates package exports;
it does not update names already copied by a consumer's star import.

Supported helpers: build_settings, configure; config.env env/env_bool/env_int/
env_list/env_path/load_environment; config.loader deep_merge/get_config; and
config.validation validate_settings. All module paths are under did_djcore.
get_config returns the supplied fallback when missing, not the defaults table.
Private underscore-prefixed helpers are not compatibility APIs.

## Role redirects

AUTH_ROLE_REDIRECTS=staff=/staff/,student=/learning/

Entries are comma-separated role=target pairs; whitespace is trimmed, malformed
entries are ignored and the last duplicate role wins for 1.1.0 compatibility.
Explicit nested CORE_CONFIG.CORE.AUTH_ROLE_REDIRECTS overrides merge by role.
Role lookup is exact string matching. Login and denied-role redirects use the
mapping, then CORE_CONFIG.CORE.LOGIN_REDIRECT_URL (default /dashboard/); setting
only top-level LOGIN_REDIRECT_URL does not replace that nested fallback.
These are redirects, not authorization. AUTH_DENY_BEHAVIOR=forbidden returns 403
instead on role denial. Use reviewed local absolute paths; existing Django URL
names and external targets remain accepted for compatibility. Never build this
mapping from request input. Avoid cycles and test every role; external targets
are a deliberate trust decision, not automatically validated by the package.

## Production controls and overrides

| Control | Existing default / behavior | Override and validation guidance |
|---|---|---|
| SECRET_KEY | Required in prod; random per-process dev/test fallback | Blank/whitespace prod key rejected. Short, low-diversity or django-insecure- keys produce core.W003, not a new hard failure. Use a generated high-entropy key, preferably >=50 characters; length is not an entropy guarantee |
| DEBUG/hosts/TLS/cookies | prod DEBUG=False; explicit hosts; HTTPS redirect and secure cookies | Effective unsafe values fail checks and explicit validate_settings. CORE_REQUIRE_EXACT_HOSTS=false allows reviewed subdomains, not '*' |
| HSTS | One year prod; subdomains/preload off | Preload needs subdomains and >=one year; prod nonpositive HSTS fails checks |
| CSRF/CORS | CSRF middleware on; CORS off | Explicit origins only, HTTPS in prod. CSRF permits deliberate subdomain wildcard; CORS does not. Credentials require trusted frontend origins. CORS is not authentication or CSRF protection |
| Proxies | Trust off, SECURE_PROXY_SSL_HEADER=None | Enable CORE_TRUST_PROXY only with immediate peer CIDRs and sanitized headers. Raw Django SSL-header override warns because it bypasses package peer validation |
| CSP | Enforced nonce-based policy; report-only empty | CORE_CSP_ADDITIONS and directive-specific variables extend safely. Direct SECURE_CSP/SECURE_CSP_REPORT_ONLY settings remain explicit overrides; empty prod enforcement warns. Report-only never blocks and no collector is supplied |
| Redis | Required shared fail-closed limits in prod | Disabling limits, required Redis, or enabling ignored cache errors fails checks; RATE_LIMIT_FAIL_CLOSED=False now also fails. Use private authenticated Redis/TLS and deployment-specific prefix |
| Database | Non-SQLite named DB required in prod | TLS is not silently forced: private socket/proxy deployments remain valid. Review remote transport, certificates and driver-specific verification |

validate_settings is an explicit startup gate for effective settings and returns
warnings. Ordinary settings builds retain existing override behavior; run Django
check and check --deploy as release gates. System checks also inspect effective
MAILERS.default SMTP options (host and mutually exclusive TLS/SSL). WSGI startup
does not automatically run every Django check. Do not silence errors to simulate
validation; correct the configuration or remain on the previous artifact pending
migration. No security-default changes or migrations are included in Phase 1.

## MySQL, PostgreSQL and Redis

These are existing features, not new Phase 1 settings. DATABASE_URL supports
postgres/postgresql and mysql aliases; explicit DB_* values override URL parts.
Postgres supports DB_SSLMODE and DB_CONNECT_TIMEOUT. Prefer verify-full with
trusted CA configuration for remote hosts. MySQL supports DB_CHARSET,
DB_SSL_CA/DB_SSL_CERT/DB_SSL_KEY and DB_CONNECT_TIMEOUT; verify driver behavior
against the target server. DB_CONN_MAX_AGE controls connection reuse. Install
psycopg or mysqlclient separately. PyMySQL URL spelling does not install a driver.
Redis URL, prefix, socket/connect timeouts and health interval are supported.
See [HOSTING.md](HOSTING.md) for disposable database test and deployment guidance.

## Authentication, logging and troubleshooting

Use [README-SESSION.md](README-SESSION.md), [README-API.md](README-API.md) or
[README-HYBRID.md](README-HYBRID.md). JWT defaults do not authenticate DRF from
session cookies. Public registration and session activation resend can be disabled.
For admin-created accounts use inactive users with unusable passwords and the
existing send_initial_password_setup service. Roles/tenant policy are yours.
Setup completion is not general forced first-login password-change enforcement.
Password change/reset exists; custom completion hooks and account-wide revocation
remain future work. Review sessions, refresh tokens and API keys separately.

core.security uses JSONAuditFormatter; core.app and Django use console text.
Configure LOGGING handlers for external sinks or rotating files as a consumer.
No packaged database audit sink or health endpoint is provided. Request IDs are
read from X-Request-ID, not generated/validated. Never add raw bodies, passwords,
headers, cookies or tokens to logs. Restrict access and retention; email hashes
and IPs remain sensitive. Review sink failure behavior and resource cost.

On startup errors, check variable names/types without printing secret values.
Invalid invitation rates now fail at construction; supported syntax remains
N/s, N/m, N/h, N/d, not N/10m. Parser diagnostics no longer echo invalid boolean,
integer or database-port inputs. Existing shorter keys remain warnings: plan key
rotation and SECRET_KEY_FALLBACKS deliberately, including JWT signing behavior
and sessions. Test upgrades in disposable consumer copies before changing pins.
