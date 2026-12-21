# AI Agent Reference — API/JWT Authentication

## Use this document when

The project uses the package's API/JWT authentication flow.

Read:

```text
AI-AGENT.md
DID-DJCORE.md
AUTH-API.md
SECURITY.md
```

before implementing authentication-dependent features.

## Authentication architecture

The API project uses:

- Django as the web framework;
- DRF for API views;
- JWT access/refresh tokens;
- package-provided API authentication routes;
- browser UI pages that call the API;
- `localStorage` in the documented frontend examples for access/refresh tokens;
- centralized API request/refresh/logout logic.

## Required URL configuration

The documented API setup includes:

```python
path(
    "auth/",
    include("did_djcore.auth.urls"),
)

path(
    "api/auth/",
    include("did_djcore.auth.api_urls"),
)
```

Project-specific UI/API routes remain in application URL files.

## settings.py

The API documentation uses:

```python
LOGIN_URL = "/login/"
```

when the project provides its own JWT login page.

The settings file must load `.env` before:

```python
from did_djcore import *
```

## Authentication API routes

The package documentation demonstrates routes for:

```text
/api/auth/login/
/api/auth/register/
/api/auth/refresh/
/api/auth/logout/
/api/auth/change-password/
```

Password reset and activation functionality is also included by the package authentication URLs.

Do not assume an undocumented endpoint exists. Inspect the package and project routes when adding new API calls.

## Login flow

The documented browser flow is:

1. User enters email/password.
2. Browser sends `POST` to the package login endpoint.
3. API returns access/refresh token data on success.
4. Frontend stores the tokens.
5. Frontend retrieves authenticated profile information.
6. Frontend selects a route based on the user's role.
7. User enters the role-specific portal.

Invalid credentials and inactive accounts return the same generic login error;
do not add a frontend distinction that would disclose whether an email is
registered. Registration and password-reset success responses are also
intentionally neutral.

Role routes documented in the API sample include:

```text
admin
manager
officer
cashier
customer
```

The exact destination paths are project-specific and must be verified in the current project.

## Registration flow

The documented registration UI:

1. collects first name;
2. collects last name;
3. collects email;
4. collects password;
5. confirms the password;
6. sends JSON to the registration API;
7. displays validation errors;
8. tells the user to check email after successful registration.

Do not duplicate registration logic in frontend code if the package endpoint already performs the required validation.

Package activation only toggles `is_active`. It does not set custom
`is_email_verified` fields or organization policy. For an application-owned
invite, read `../README-HYBRID.md` and call the supported initial-password
service only after the consumer has authorized the invitation.

## CSP event handling

The API sample uses:

```text
static/csp-events.js
```

because CSP restrictions can prevent ordinary inline event handlers and inline JavaScript.

When adding interactive UI:

- prefer external JavaScript files;
- use the existing CSP event pattern where appropriate;
- do not add arbitrary `onclick` handlers;
- do not weaken CSP merely to make a UI shortcut work.

## Centralized API request handling

The documented API browser layer uses:

```text
static/api-refresh-logout.js
```

It provides functions such as:

```text
getAccessToken()
getRefreshToken()
forceLogout()
logout()
refreshAccessToken()
apiRequest()
apiDownload()
```

The intended flow is:

```text
API request
    ↓
401?
    ↓ yes
refresh access token
    ↓
retry request
    ↓
refresh fails → logout
```

When a project already uses this helper, new authenticated API requests should use `apiRequest()` rather than duplicating token refresh logic.

## Profile API

The documented project example creates a profile API using DRF:

```python
permission_classes = [IsAuthenticated]
```

The profile serializer exposes:

```text
first_name
last_name
email
```

The example does not support changing email through this profile update endpoint.

### Important route verification

The source documentation contains examples using both:

```text
/api/auth/profile/
```

and:

```text
/api/profile/
```

The application example defines:

```text
/api/profile/
```

through `users/urls.py`.

Therefore an AI agent must inspect the actual current route before changing profile JavaScript or backend code.

## Password change

The documented frontend sends:

```text
POST /api/auth/change-password/
```

with:

```json
{
  "current_password": "...",
  "new_password": "..."
}
```

After a successful password change, the documented frontend forces logout.

Do not retain stale authentication state after a password-security event unless the current backend explicitly defines another safe behavior.

## Role-based API authorization

Use authentication plus role permission:

```python
permission_classes = [
    IsAuthenticated,
    role_permission("customer"),
]
```

For multiple allowed roles, use the package's supported role permission mechanism.

Do not rely only on frontend route hiding. The API itself must enforce authorization.

## API rate limits

Documented API settings include:

```text
API_PUBLIC_RATE
API_AUTHENTICATED_RATE
API_LOGIN_RATE
API_REGISTER_RATE
API_RESET_RATE
```

The source documentation also notes additional manual rate checks in some authentication API views.

An agent must inspect the current package implementation before removing or duplicating rate-limit calls.

## API download pattern

The documented helper:

```javascript
apiDownload(url, filename)
```

uses the centralized authenticated request flow and converts the response to a Blob before triggering a browser download.

Use this pattern for authenticated file downloads when the project already has the helper.

## API implementation rule

For a new API feature:

1. define the backend endpoint;
2. add authentication;
3. add role/permission checks;
4. add object-level authorization if needed;
5. add rate limiting if sensitive;
6. add the frontend request through `apiRequest()`;
7. preserve CSP;
8. test success/401/403/validation/rate-limit cases.

## Phase 2 integration routing

Read [AUTH-EXTENSIONS.md](../AUTH-EXTENSIONS.md) before replacing registration
or password flows. Use the opt-in form and credential-free completion hooks.
Keep email mode by default, require compatible username models for identifier
mode, and never add fallback backends in that mode. Transactional extensions
require default-database user/pending writes; consumer profile writes must use
the same database. Do not claim forced password enforcement or durable delivery.

## Unreleased Phase 3 rate-limit contract

Read [Rate limiting](../RATE-LIMITING.md) before configuring explicit durations
or first-attempt windows. Defaults remain package fixed / DRF sliding; package
DRF parsers differ from stock DRF. Document the DRF HMAC namespace budget reset.
Require disposable real Redis tests for concurrency claims, preserve production
fail-closed behavior, and keep shared-IP and identifier budgets separate.

## Phase 4 integration

Read [Account lifecycle](../LIFECYCLE.md). Opt-in only; authorize service callers,
keep primary DB reads/password-aware JWT and lifecycle session/JWT authenticators,
audit per-view overrides, reissue legacy invitations, and run Django checks.
Revocation invalidates the password and requires new recovery. No consumer edits
or upgrades are implied. Do not claim stateless JWT or in-flight revocation.


Phase 5 consumers: read [logging/correlation](../LOGGING.md). Preserve default text
console and security JSON; request IDs and file logging are opt-in. Do not log
credentials/bodies or add DB audit writes. Respect original socket-peer boundaries,
private log ACLs and single-process rotation limits. Review custom access logs and
external handlers independently; package redaction does not sanitize arbitrary app
messages. No new health endpoint or mandatory exporter is provided.
