# AI Agent Reference — Session-based Authentication

## Use this document when

The project uses Django session/form authentication.

Read:

```text
AI-AGENT.md
DID-DJCORE.md
AUTH-SESSION.md
SECURITY.md
```

before implementing authentication-dependent features.

## Authentication architecture

The session project uses Django's browser/session authentication through the package's authentication URLs.

The documented route configuration is:

```python
path(
    "auth/",
    include("did_djcore.auth.urls"),
)
```

## Authentication pages

The package provides routes for:

```text
/auth/login/
/auth/register/
/auth/password-reset/
```

The package templates can be overridden under:

```text
templates/core_auth/
```

Documented override files include:

```text
login.html
register.html
password_reset_request.html
password_reset_confirm.html
```

Keep the Django form/CSRF flow intact when replacing these templates.

## Registration

The registration page uses a normal Django POST form and includes:

```django
{% csrf_token %}
```

The documented behavior sends a verification email after registration.

The package's activation endpoint only sets Django `is_active`; it does not
set custom fields such as `is_email_verified`. Keep custom email-verification,
invitation, tenant, and role rules in the consumer. For pre-created users,
follow the version-matched `../README-HYBRID.md` invitation example.

Do not bypass account activation requirements in application code.

The login page intentionally uses the same invalid-credentials message for
wrong passwords and inactive accounts. Keep registration, reset, and
activation-resend responses neutral to avoid account enumeration.

## Role redirects

Session projects can configure:

```text
AUTH_ROLE_REDIRECTS
```

Example:

```text
AUTH_ROLE_REDIRECTS=manager=/manager/,admin=/admin/,customer=/customer/,officer=/officer/,cashier=/cashier/
```

The role names must match the configured `CustomUser.role` choices.

The documented session configuration uses:

```text
AUTH_DENY_BEHAVIOR=redirect
```

for role-based denied access.

Do not assume redirect behavior if the current project's `.env` uses `forbidden`.

## Login-required views

For function-based views:

```python
from django.contrib.auth.decorators import login_required

@login_required
def dashboard(request):
    return render(request, "dashboard.html")
```

Use `@login_required` whenever a page requires an authenticated session.

## Role-required views

Use:

```python
from did_djcore.auth.decorators import role_required

@role_required("customer")
def index(request):
    return render(request, "customer/index.html")
```

Role checks should protect server-side views, not merely navigation links.

## Permissions

Django model permissions are appropriate when access is tied to a specific capability.

Example permission:

```python
class ProfileNote(models.Model):
    class Meta:
        permissions = [
            (
                "review_profilenote",
                "Can review profile notes",
            )
        ]
```

Protect the view:

```python
from django.contrib.auth.decorators import permission_required

@permission_required(
    "users.review_profilenote",
    raise_exception=True,
)
def review_notes(request):
    ...
```

The exact app label must match the model's actual Django application.

Templates can check:

```django
{% if perms.users.review_profilenote %}
```

## Object ownership

A user being authenticated does not automatically mean they can access every object.

The documented pattern checks ownership:

```python
if (
    note.owner_id != request.user.id
    and not request.user.is_superuser
    and request.user.role != "moderator"
):
    raise HttpResponseForbidden(...)
```

For sensitive records, implement object-level authorization explicitly.

## Rate limiting

The documented session example secures an export operation using:

```python
@login_required
@permission_required(
    "students.export_report",
    raise_exception=True,
)
@require_POST
@rate_limit(ip_key, "3/m")
def export_report(request):
    ...
```

The order and exact decorator behavior should be preserved unless the project's current implementation requires a deliberate change.

## Class-based views

Session projects can use:

### LoginRequiredMixin

```python
class DashboardView(LoginRequiredMixin, DetailView):
    ...
```

### Role restriction

The documentation uses:

```python
@method_decorator(
    role_required("moderator"),
    name="dispatch",
)
class ModerationView(LoginRequiredMixin, DetailView):
    ...
```

### PermissionRequiredMixin

```python
class ReviewView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    DetailView,
):
    permission_required = "students.review_student"
    raise_exception = True
```

### Object-level checks

For object-specific access, override/extend dispatch logic and verify the current user can access the retrieved object.

## Logout

The documented session logout uses a POST form:

```html
<form method="post" action="/auth/logout/">
    {% csrf_token %}
    <button type="submit">Log out</button>
</form>
```

Prefer the package/Django logout route instead of implementing a custom session-clearing mechanism.

## Session implementation rule

For a new session-based feature:

1. require authentication;
2. require the appropriate role if applicable;
3. require the appropriate Django permission if applicable;
4. verify object ownership where applicable;
5. rate-limit sensitive actions;
6. preserve CSRF protection;
7. keep logout/session behavior inside the established authentication flow.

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
