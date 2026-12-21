# Hybrid session and API authentication

Use this guide when one Django project serves browser users through Django
sessions and API clients through JWT bearer tokens. Start with
[START-HERE.md](START-HERE.md), then use
[CONFIGURATION.md](CONFIGURATION.md) for exact settings and defaults. The
[session guide](README-SESSION.md) and [API guide](README-API.md) have the full
mode-specific workflows.

## Install and route both modes

Install the API and Redis extras when those features are needed:

```bash
python -m pip install "did-djcore[full]"
```

Set `CORE_ENABLE_API=true` before importing package settings, run migrations,
and add both URL includes:

```python
from django.urls import include, path

urlpatterns = [
    path("auth/", include("did_djcore.auth.urls")),
    path("api/auth/", include("did_djcore.auth.api_urls")),
]
```

`CORE_ENABLE_API=true` enables the optional DRF/JWT components; it does not
disable the browser session routes. The package defaults DRF to JWT bearer
authentication. Its API views do not accept the Django session cookie. The
same user can sign in independently through each mode; logging out of one mode
does not log out of the other.

## Choose the mode at each boundary

| Client | Sign-in | Protected request | CSRF behavior |
| --- | --- | --- | --- |
| Same-origin browser pages | `POST /auth/login/` | Django session cookie | Django CSRF token required on unsafe form requests. |
| API client or mobile client | `POST /api/auth/login/` | `Authorization: Bearer <access>` | No browser cookie; bearer tokens must not be placed in URLs. |
| Browser SPA using API JWT | Consumer-designed login/BFF flow | Prefer a backend-for-frontend; if browser code handles JWT directly, avoid persistent script-readable storage. | The package API is JWT-only. If the consumer adds cookie authentication, it owns CSRF, CORS, and cookie controls. |

For browser form authentication, retain `CsrfViewMiddleware` and include
`{% csrf_token %}` in every unsafe form. API requests use access tokens and
refresh tokens. Refresh rotation and revocation behavior are in
[README-API.md](README-API.md); do not assume that an API logout clears a
browser session.

Keep project authorization in the consumer: role assignment, organization
membership, object ownership, and custom verification flags are not inferred
from successful authentication. In particular, DID-DJCore activation only
sets Django's `is_active`; it does not set an application field such as
`is_email_verified`.

## Public registration controls

The compatibility defaults leave public registration and the session
activation-resend form enabled. Set these before package settings import:

```env
AUTH_PUBLIC_REGISTRATION_ENABLED=false
AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED=false
```

The first setting hides both package session and API registration routes with
404 responses. The second hides the package session resend form; the package
does not ship an API resend route. Both settings gate public package routes,
not trusted calls from application code. The full limits and security
tradeoffs are in [CONFIGURATION.md](CONFIGURATION.md).

The resend control is session-only: changing
`AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` has no effect on an
application-defined API route. An API or hybrid consumer that needs resend
must add and secure its own endpoint. Apply both an IP/network budget and a
shared normalized-email budget (using the configured shared Redis cache in a
multi-process deployment), and return the same neutral response for eligible
and ineligible addresses. Keep the email normalization, cooldown and abuse
policy appropriate to the application. The detailed example in
[README-API.md](README-API.md#activation-resend-after-registration) shows how
to call the package service; it remains application-owned routing and policy.

## Invite a provisioned user to set an initial password

An application can pre-create a user for an invitation, staff approval, or
other trusted workflow. The application must authorize the invitation and
apply its own email, tenant, and role policy. Save the user inactive with an
unusable password, then invoke the package service:

```python
from users.models import CustomUser
from did_djcore.auth.services import send_initial_password_setup

def provision_invited_user(request, *, email, first_name, last_name, api=False):
    # Authorize the invite and assign tenant/role policy before this point.
    user = CustomUser.objects.create_user(
        email=email,
        password=None,
        first_name=first_name,
        last_name=last_name,
        is_active=False,
    )
    user.set_unusable_password()
    user.save(update_fields=["password"])
    send_initial_password_setup(request=request, user=user, api=api)
    return user
```

The sample `CustomUser` accepts these fields. Adapt its construction for the
consumer's model and required fields; do not skip the application's
authorization, duplicate-account, tenant, or role checks.

Use one call for a given invitation. Session links open a password form. API
links support GET to confirm the invitation and POST JSON
`{"password":"..."}` to `/api/auth/invitation/set-password/<uid>/<token>/`.
The package validates the password, sets it, activates the account, and
consumes its pending invitation. The link expires after `AUTH_VERIFY_HOURS`
(24 hours by default), cannot be used as an ordinary activation token, and
cannot be replayed after successful completion. The API call returns success
but does not issue JWTs; the user signs in separately. Attempts are limited
both per invitation and per source IP. The session IP default is
`AUTH_INVITATION_NETWORK_RATE=100/m`; the API uses the DRF `API_PUBLIC_RATE`
default of `100/min`. Tune both for the expected shared-network traffic and
the deployment's capacity.

Completion locks the user and pending-invitation rows while it changes the
account and consumes the invitation. The package test suite exercises the
flow on SQLite; run the disposable database integration tests for any
supported database engine before relying on database-specific concurrency
behavior.

The service rejects a user that is active or already has a usable password.
It does not set custom `is_email_verified` fields, assign roles, check
invitation ownership, or enforce an organization's approval state. Keep those
decisions in the application and test them before sending the link.

## Redis and deployment

For local development, the default local-memory cache can exercise a single
process. It does not share counters across workers. Install the `[redis]` extra
and run a disposable local Redis if you need to test shared limits. Production
authentication limits require private shared Redis with the deployment's
TLS, authentication, timeout, failover, and availability settings verified.
`django-redis` supplies Django cache integration; it does not provide
`channels-redis` or a WebSocket server. See [HOSTING.md](HOSTING.md).

## Opt-in authentication extensions (unreleased Phase 2)

See [AUTH-EXTENSIONS.md](AUTH-EXTENSIONS.md) for CORE_REGISTRATION_FORM,
CORE_PASSWORD_TRANSACTION_HOOKS, CORE_PASSWORD_COMMIT_HOOKS and
CORE_AUTH_LOGIN_MODE. Defaults remain email login and no extensions. Session
extra fields use registration- prefixes; API uses registration_fields JSON.
Callbacks receive only event IDs, user IDs, operation and database alias.
No general forced-password-change or broad revocation service is included.

## Unreleased Phase 3 rate windows

See [Rate limiting](RATE-LIMITING.md) for explicit durations, independent package
and DRF window selectors, shared-network examples, fail-closed Redis requirements
and the DRF HMAC-key upgrade/reset notice. Fixed package windows and sliding DRF
windows remain defaults. Never assume stock DRF parses `5/10m`.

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
