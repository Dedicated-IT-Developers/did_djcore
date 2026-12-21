# AI Agent Reference — Security Model

## Purpose

Use this document whenever a feature touches authentication, authorization, APIs, sensitive actions, files, external resources, or production configuration.

## Authorization layers

Use the smallest appropriate layer, and combine layers when required:

```text
Authentication
    ↓
Role authorization
    ↓
Permission authorization
    ↓
Object ownership / object-level authorization
    ↓
Rate limiting
```

### Authentication

Answers:

> Is the request associated with an authenticated user?

Session:

```python
@login_required
```

DRF:

```python
permission_classes = [IsAuthenticated]
```

### Role authorization

Answers:

> Is the user's application role allowed?

Session:

```python
@role_required("customer")
```

API:

```python
role_permission("customer")
```

### Permission authorization

Answers:

> Does the user have a specific capability?

Django:

```python
@permission_required(
    "students.export_report",
    raise_exception=True,
)
```

DRF should use a permission class that checks the appropriate Django permission when model permissions are required.

### Object-level authorization

Answers:

> Can this user access this specific record?

Do not stop at `IsAuthenticated`.

Typical logic checks:

- owner ID;
- privileged/superuser status;
- permitted role;
- explicit object-level permission.

## Rate limiting

The package documentation includes authentication-specific and application-specific rate limits.

Examples:

```text
AUTH_LOGIN_RATE
AUTH_REGISTER_RATE
AUTH_ACTIVATION_RESEND_RATE
AUTH_PASSWORD_RESET_RATE
AUTH_PASSWORD_CHANGE_RATE
```

API examples:

```text
API_PUBLIC_RATE
API_AUTHENTICATED_RATE
API_LOGIN_RATE
API_REGISTER_RATE
API_RESET_RATE
```

Sensitive custom operations can use DRF throttling or the documented application rate-limit decorator.

Do not remove throttling merely because authentication exists.

The package's safer default network budgets are `10/m` for login and `5/m`
for registration; API defaults are `10/min` and `5/min`. Identifier budgets
apply across client IPs, while network budgets protect a single shared source
network. Tune both layers for office or carrier NATs, but keep a separate
identifier budget to limit password guessing. Login responses are intentionally
generic for invalid and inactive accounts; registration, reset, and activation
resend responses must remain neutral so they cannot be used for enumeration.

For a controlled classroom/shared-network burst, `CONFIGURATION.md` documents
an optional 120-per-minute package and DRF profile with 20% headroom for 100
distinct valid users in one fixed minute. It assumes one request per user and
shared Redis across workers. Higher network limits improve legitimate shared-IP
throughput but increase the blast radius of automated guessing and registration
floods; retain the cross-IP identifier budgets and tune the profile to the
deployment's capacity and abuse model.

The authoritative configuration reference also covers `DATABASE_URL` and
driver-specific TLS options, Redis prefixes/timeouts, upload body/field/file
limits, Permissions-Policy, private-response cache controls, session lifetime,
legacy password-hasher compatibility, and the filesystem/object-storage
boundary. These settings do not replace consumer-level object authorization
or provider proxy/storage/ACL review.

## Redis

The package supports Redis-backed functionality.

Production examples use:

```text
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
REDIS_URL=...
```

If Redis is configured as required, the application should not silently fall back to an insecure/unintended cache implementation.

## CSRF

Session/form authentication requires CSRF protection.

Keep:

```django
{% csrf_token %}
```

in POST forms.

When configuring trusted origins, use explicit HTTPS origins in production.

Do not disable CSRF globally to make an endpoint work.

## CSP

The package documentation includes CSP configuration such as:

```text
CORE_CSP_ADDITIONS
CORE_CSP_SCRIPT_SRC
CORE_CSP_STYLE_SRC
CORE_CSP_IMG_SRC
CORE_CSP_FONT_SRC
CORE_CSP_CONNECT_SRC
CORE_CSP_MEDIA_SRC
CORE_CSP_FRAME_SRC
CORE_CSP_OBJECT_SRC
CORE_CSP_MANIFEST_SRC
CORE_CSP_WORKER_SRC
```

Add only explicitly approved external sources.

Avoid:

```text
*
```

and unsafe CSP keywords unless the package/project explicitly requires them and the security trade-off has been reviewed.

The API sample uses external JavaScript plus `csp-events.js` instead of ordinary inline event handlers.

## HTTPS and cookies

Production configuration should use HTTPS.

Review:

- `CORE_PUBLIC_ORIGIN`
- `CSRF_TRUSTED_ORIGINS`
- HSTS settings
- secure cookie settings supplied by the package
- reverse-proxy trust settings

Do not enable proxy trust for arbitrary networks.

## Reverse proxy

The documentation supports controlled reverse-proxy configuration:

```text
CORE_TRUST_PROXY=true
CORE_TRUSTED_PROXY_CIDRS=...
```

Only trust known proxy networks.

## CORS

Enable CORS only when a separate browser frontend needs cross-origin access.

Use explicit origins:

```text
CORS_ALLOWED_ORIGINS=https://app.example.com
```

Do not use permissive wildcard origins for authenticated production APIs unless the architecture explicitly requires and safely supports them.

## File uploads

The documented production configuration includes:

```text
MAX_UPLOAD_BYTES
MAX_MEMORY_UPLOAD_BYTES
```

When implementing uploads, enforce application-level validation in addition to global size limits:

- expected file type;
- content validation;
- authorization;
- ownership;
- safe storage;
- safe filenames/paths;
- rate limits where appropriate.

## Error handling

Public responses must not expose internal implementation details.

Do not return:

- stack traces;
- database SQL;
- filesystem paths;
- secret values;
- raw exception messages;
- internal package details.

Log useful diagnostic information server-side according to the project's logging policy.

## Security review checklist

Before considering a feature complete:

- [ ] Authentication required where needed.
- [ ] Correct role restriction.
- [ ] Correct Django/DRF permission.
- [ ] Object ownership checked where needed.
- [ ] Sensitive operations rate-limited.
- [ ] CSRF preserved for session forms.
- [ ] CSP preserved.
- [ ] CORS explicitly configured.
- [ ] HTTPS assumptions respected.
- [ ] Secrets remain outside source code.
- [ ] Redis configuration remains consistent.
- [ ] Error responses do not leak internals.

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
