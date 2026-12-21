# did-djcore — Session-based Authentication

This guide contains the **session-based authentication implementation** for `did-djcore`. It assumes the general Django project setup in `README.md` has already been completed.

> **Configuration authority:** [CONFIGURATION.md](CONFIGURATION.md) defines
> the package defaults and secure production profile.


> **Flow:** General setup → authentication URLs → template overrides → sample app → decorators → permissions → data-owner checks → rate limiting → CBV security → logout.

# Installations:

Complete the general project foundation first, then use this document for the session-based authentication flow.

open: `README.md`

In the application's `.env`, start with these session settings. Process
environment variables take precedence over `.env`; the project loads `.env`
before importing package settings. Enable public role selection only after the
application user model defines the listed choices. The main guide's model has
`customer` and `applicant` as unprivileged examples.

```env
DJANGO_ENV=dev
SECRET_KEY=replace-with-a-long-local-development-secret
ALLOWED_HOSTS=localhost,127.0.0.1
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3
AUTH_USER_MODEL=users.CustomUser
AUTH_ROLE_FIELD=role
AUTH_DEFAULT_ROLE=customer
ALLOW_ROLE_ON_REGISTRATION=false
ROLES_ON_REGISTRATION=customer,applicant
AUTH_ROLE_REDIRECTS=customer=/customer/,applicant=/customer/,admin=/admin/
AUTH_DENY_BEHAVIOR=forbidden
LOGIN_URL=/auth/login/
LOGIN_REDIRECT_URL=/customer/
LOGOUT_REDIRECT_URL=/auth/login/
CORE_PUBLIC_ORIGIN=http://localhost:8000
AUTH_VERIFY_HOURS=24
AUTH_RESET_SECONDS=3600
AUTH_PUBLIC_REGISTRATION_ENABLED=true
AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED=true
PASSWORD_MIN_LENGTH=12
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h
AUTH_INVITATION_NETWORK_RATE=100/m
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
CORE_ENABLE_RATE_LIMITING=true
CORE_ENABLE_REDIS=false
CORE_REDIS_REQUIRED=false
REDIS_URL=redis://127.0.0.1:6379/1
CORE_ENABLE_API=false
CORE_ENABLE_API_KEYS=false
CORE_ENABLE_CORS=false
CORS_ALLOWED_ORIGINS=
CORE_CORS_ALLOW_CREDENTIALS=false
CSRF_TRUSTED_ORIGINS=
SESSION_COOKIE_SAMESITE=Lax
CSRF_COOKIE_SAMESITE=Lax
CORE_TRUST_PROXY=false
CORE_TRUSTED_PROXY_CIDRS=
# Dev/test uses console email; production uses SMTP and requires EMAIL_HOST.
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST=
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_USE_SSL=false
EMAIL_TIMEOUT=10
DEFAULT_FROM_EMAIL=webmaster@localhost
```

`ALLOW_ROLE_ON_REGISTRATION=false` is the secure default. To display a public
role selector in this example, set it to `true` while keeping
`ROLES_ON_REGISTRATION=customer,applicant`; do not include `admin`, `manager`,
staff, or other privileged roles. `python manage.py check` reports a missing
role field, missing choices, or an invalid allow-list as `core.E009`.

For production, set `DJANGO_ENV=prod`, a secret `SECRET_KEY`, exact
`ALLOWED_HOSTS`, HTTPS `CORE_PUBLIC_ORIGIN` and `CSRF_TRUSTED_ORIGINS`, a
non-SQLite database, and SMTP values. Set `CORE_ENABLE_REDIS=true`,
`CORE_REDIS_REQUIRED=true`, and a private `REDIS_URL`; production auth rate
limits require the shared cache. Keep secure cookies and HTTPS redirect enabled.
Replace the development values with deployment secrets and infrastructure:

```env
DJANGO_ENV=prod
SECRET_KEY=INJECT-FROM-SECRET-MANAGER
ALLOWED_HOSTS=www.example.com
CORE_PUBLIC_ORIGIN=https://www.example.com
CSRF_TRUSTED_ORIGINS=https://www.example.com
DB_ENGINE=django.db.backends.postgresql
DB_NAME=appdb
DB_USER=appuser
DB_PASSWORD=INJECT-FROM-SECRET-MANAGER
DB_HOST=database.internal
DB_PORT=5432
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
REDIS_URL=rediss://private-redis.internal:6380/1
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_USE_SSL=false
EMAIL_USER=no-reply@example.com
EMAIL_PASSWORD=INJECT-FROM-SECRET-MANAGER
DEFAULT_FROM_EMAIL=no-reply@example.com
SECURE_HSTS_SECONDS=31536000
CORE_HSTS_INCLUDE_SUBDOMAINS=false
CORE_HSTS_PRELOAD=false
```

Install the chosen PostgreSQL driver in the application environment. Keep the
credential placeholders above out of deployed files; inject real values
through environment variables or a secret manager.
Use `SESSION_COOKIE_SAMESITE=None` and `CSRF_COOKIE_SAMESITE=None` only for a
truly cross-site HTTPS cookie flow. HSTS subdomains/preload require separate
review of every covered host. The package uses simple static storage in
dev/test and manifest storage in production; run `collectstatic` for deployment.
Set `CORE_TRUST_PROXY=true` only with exact `CORE_TRUSTED_PROXY_CIDRS` for the
proxy connecting to Django. The middleware validates the full
`X-Forwarded-For` chain and takes the first untrusted client address when
walking backward from that proxy; direct clients cannot supply a trusted
forwarded scheme. Keep `CORE_TRUST_PROXY=false` for direct local requests.
The CSP baseline rejects wildcard and unsafe script additions. Add only
directive-specific approved origins such as
`CORE_CSP_SCRIPT_SRC=https://cdn.example.com`; do not use `unsafe-inline`,
`unsafe-eval`, or `data:` for scripts.

For a separate browser origin calling application-owned `/api/` session views,
set `CORE_ENABLE_CORS=true`, an exact `CORS_ALLOWED_ORIGINS` entry, and
`CORE_CORS_ALLOW_CREDENTIALS=true`; also add that origin to
`CSRF_TRUSTED_ORIGINS`. CORS applies only under `/api/`, so the package's
`/auth/` browser pages should be served on the same origin (or through a
same-origin reverse proxy). A consuming application can expose a CSRF bootstrap
for its own API:

```python
# application urls.py / views.py
from django.http import JsonResponse
from django.urls import path
from django.middleware.csrf import get_token

def csrf_token(request):
    return JsonResponse({"csrfToken": get_token(request)})

urlpatterns += [path("api/csrf/", csrf_token)]  # append in config/urls.py
```

Browser code then calls `/api/csrf/` with `credentials: "include"` and sends
the returned token as `X-CSRFToken` on unsafe requests, also with credentials.
The browser's origin must be listed in both CORS and CSRF settings. CORS is
not a CSRF defense; keep `CsrfViewMiddleware` enabled.


### config/urls.py:

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('did_djcore.auth.urls')),
]
```
The package now serves `GET/POST /auth/login/`, `GET/POST /auth/register/`,
`GET/POST /auth/activation/resend/`, `GET/POST /auth/password-reset/`,
`GET/POST /auth/change-password/`, `GET/POST /auth/invitation/set-password/<uid>/<token>/`,
and `POST /auth/logout/`. Links in the
activation and reset emails also use the included `auth/` routes and the
configured `CORE_PUBLIC_ORIGIN`, never an arbitrary request Host header.

# Overriding authentication Templates:

These templates let the project replace the package's default authentication pages while retaining the package authentication flow.

### templates\core_auth\login.html

```html
<h1>Sign in</h1>
<p class="muted">Use your email address and password.</p>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    {% if form.non_field_errors %}<div class="error">{{ form.non_field_errors }}</div>{% endif %}
    <button type="submit">Sign in</button>
</form>
<p><a href="{% url 'core_auth:register' %}">Create an account</a></p>
<p><a href="{% url 'core_auth:password_reset_request' %}">Forgot password?</a></p>
<p><a href="{% url 'core_auth:activation_resend' %}">Resend activation email</a></p>
```

### templates\core_auth\register.html
```html
<h1>Create account</h1>
<p class="muted">A verification email will be sent after registration.</p>
<form method="post">
    {% csrf_token %}
    {{ form.email.errors }}
    <p>{{ form.email.label_tag }} {{ form.email }}</p>
    <p>{{ form.first_name.label_tag }} {{ form.first_name }}</p>
    <p>{{ form.last_name.label_tag }} {{ form.last_name }}</p>
    {% if form.role %}<p>{{ form.role.label_tag }} {{ form.role }} {{ form.role.errors }}</p>{% endif %}
    <p>{{ form.password1.label_tag }} {{ form.password1 }} {{ form.password1.errors }}</p>
    <p>{{ form.password2.label_tag }} {{ form.password2 }} {{ form.password2.errors }}</p>
    {{ form.non_field_errors }}
    <button type="submit">Register</button>
</form>
<p><a href="{% url 'core_auth:login' %}">Already have an account?</a></p>
```

The package's `RegistrationForm` adds the configured role field only when
selection is enabled; `register_view` calls `register_user`, which validates the
allow-list again before saving. An injected `role=admin` cannot assign the
privileged role. When selection is disabled, submitted role data is ignored
and `AUTH_DEFAULT_ROLE` is used. The package sets new users inactive, creates
`PendingActivation`, and sends an email. The public form uses `password1` and
`password2`; the package API instead accepts one `password` field.
Following the package activation link sets `is_active=True` only. It does not
set consumer-specific fields such as `is_email_verified`; keep those rules in
the application.

Set `AUTH_PUBLIC_REGISTRATION_ENABLED=false` to hide this package route with a
404. The same switch hides the package API registration route. Set
`AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED=false` to hide the session resend form;
the package does not provide an API resend endpoint. Both settings default to
`true` for compatibility. They gate only package public routes and do not
prevent trusted application code from calling package services.

For application-owned overrides, keep the shared service and CSRF protection:

```python
# users/views.py — optional application replacement for package register_view
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from did_djcore.auth.config import core_config, registration_role_field, registration_roles_enabled
from did_djcore.auth.forms import RegistrationForm
from did_djcore.auth.rate_limit import ip_key, rate_limit
from did_djcore.auth.services import register_user

@rate_limit(ip_key, lambda request: core_config("CORE.AUTH_REGISTER_RATE", "5/m"), methods=["POST"])
def project_register(request):
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        values = {name: form.cleaned_data[name] for name in ("email", "first_name", "last_name")}
        role = form.cleaned_data.get(registration_role_field()) if registration_roles_enabled() else None
        try:
            register_user(request=request, password=form.cleaned_data["password1"], registration_role=role, **values)
        except (ValueError, ValidationError):
            form.add_error(None, "Registration could not be completed.")
        else:
            return redirect("core_auth:verification_sent")
    return render(request, "core_auth/register.html", {"form": form})
```

If you use this override, place `path("auth/register/", project_register)`
before the package `auth/` include in `config/urls.py`. The package route
requires no override for ordinary role selection. Keep the shared service's
validation and rate limits if adding application fields.

### templates\core_auth\password_reset_request.html
```html
<h1>Reset password</h1>
<p class="muted">Enter your email. The response is intentionally identical whether the account exists.</p>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Send reset link</button>
</form>
```

### templates\core_auth\password_reset_confirm.html
```html
<h1>Set new password</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Update password</button>
</form>
```

### templates\core_auth\activation_resend.html

The package provides `ActivationResendForm`, `activation_resend_view`, and the
`core_auth:activation_resend` URL at `/auth/activation/resend/`. Override only
the application template when presentation needs to change:

```html
<h1>Resend activation email</h1>
<p>Enter the email used to register. We cannot confirm whether an account exists.</p>
<form method="post" action="{% url 'core_auth:activation_resend' %}">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Resend activation email</button>
</form>
<a href="{% url 'core_auth:login' %}">Back to sign in</a>
```

GET only displays the form; POST requires CSRF and is limited by
`AUTH_ACTIVATION_RESEND_RATE` (default `3/h`). Every valid email submission
redirects back with the same neutral message. Only an inactive account with a
package `PendingActivation` record receives another email. Expired or invalid
activation links do not activate the account; verify `is_active` in the
database after following a link. `AUTH_VERIFY_HOURS` controls link age.
Resending does not revoke an earlier unexpired link. A 429 response includes
`Retry-After`. No JavaScript is required for the form.

The application can override both `templates/core_auth/email/activation.html`
and `.txt` (and the corresponding `password_reset.html` and `.txt`) while
retaining `activation_link` or `reset_link`. Development defaults to console
email. For SMTP, set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`,
`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USER`, `EMAIL_PASSWORD`,
`DEFAULT_FROM_EMAIL`, `EMAIL_USE_TLS` or `EMAIL_USE_SSL`, and `EMAIL_TIMEOUT`.
TLS and SSL cannot both be true; a selected SMTP backend requires a host.

### Invite a pre-created user to set an initial password

When the application creates an account through an invitation or an internal
workflow, create the user as inactive with an unusable password, save it, and
call the package's trusted service:

```python
from did_djcore.auth.services import send_initial_password_setup

user = CustomUser(email=email, first_name=first_name, last_name=last_name, is_active=False)
user.set_unusable_password()
user.save()
send_initial_password_setup(request=request, user=user)
```

For a pre-created account, use `send_initial_password_setup(request, user)`
after creating an inactive user with an unusable password. The session link
sets a password and activates the account once; it expires after
`AUTH_VERIFY_HOURS` (24 hours). Attempts are limited per invitation by
`AUTH_PASSWORD_RESET_RATE` and per IP by `AUTH_INVITATION_NETWORK_RATE`
(default `100/m`). The package does not set custom fields such as
`is_email_verified`, assign roles, or implement tenant invitation policy.
See [README-HYBRID.md](README-HYBRID.md) for the runnable provisioning
example and complete session/API flow.

# Create sample app

Use a small application to verify that authenticated pages and URL inclusion work correctly before building the application's full feature set.

`py manage.py startapp customer`

The earlier `.env` gives `customer` and `applicant` a real destination. Add
`customer` to `INSTALLED_APPS` after package import in `config/settings.py`.
```environment
# .env
AUTH_ROLE_REDIRECTS=customer=/customer/,applicant=/customer/,admin=/admin/
```

### customer\views.py

- let's create views

```python
from django.shortcuts import render
from did_djcore.auth.decorators import role_required

@role_required("customer", "applicant")
def index(request):
    return render(request, 'customer/index.html')
```

### customer\urls.py
```python
from django.urls import path
from .views import index
urlpatterns = [
    path('', index, name='index'),
]
```

### Activate urls on config
- config\urls.py

```python
from django.contrib import admin
from django.urls import path, include
urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('did_djcore.auth.urls')),

    path('customer/', include('customer.urls')), # customer page
]
```

### Then Create your `templates\customer\index.html`

```html
<main>
    <h1>Customer Dashboard</h1>
    <p>Welcome to your account.</p>

    <section>
        <h2>Quick Links</h2>
        <ul>
            <li><a href="{% url 'core_auth:change_password' %}">Change password</a></li>
            <li>
                <form method="post" action="/auth/logout/">
                    {% csrf_token %}
                    <button type="submit">Log out</button>
                </form>
            </li>
        </ul>
    </section>
</main>
```

## Decorators

Decorators provide request-level access controls for session-based browser views.

### Login Required:

Require an authenticated session before allowing the view to execute.

- example:

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required
def dashboard(request):
    return render(request, "customer/index.html")
```

For the customer route above, keep the stronger role check already shown:

```python
@role_required("customer", "applicant")
def index(request):
    return render(request, "customer/index.html")
```

### Role Required:

Restrict a view to users with the required application role.

- example:

```python
from did_djcore.auth.decorators import role_required

@role_required("admin")
def admin_panel(request):
    return render(request, "customer/index.html")

```

customer/views.py

```python
@role_required("customer", "applicant")
def index(request):
    return render(request, "customer/index.html")
```

### Permission:

Use Django model permissions when access needs to be tied to a specific capability rather than only a role.

The application owns this model and its permissions. Add it to
`customer/models.py`, then run `py manage.py makemigrations customer` and
`py manage.py migrate`:

Example:
```python
# customer/models.py
from django.conf import settings
from django.db import models

class ProfileNote(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.CharField(max_length=200)

    class Meta:
        permissions = [
            ("review_profilenote", "Can review profile notes"),
            ("export_profilenote", "Can export profile notes"),
        ]
```

Grant a permission only through a trusted admin action, for example
`user.user_permissions.add(Permission.objects.get(content_type__app_label="customer", codename="review_profilenote"))`.
Protect the view with `@permission_required("customer.review_profilenote", raise_exception=True)`:

Example:
```python
# customer/views.py
from django.contrib.auth.decorators import permission_required
from django.http import JsonResponse
from .models import ProfileNote

@permission_required("customer.review_profilenote", raise_exception=True)
def review_notes(request):
    return JsonResponse({"count": ProfileNote.objects.count()})
```

Template UI can use: `{% if perms.customer.review_profilenote %}`; the view
check remains required even if the UI hides its link.

### Checking Data Owner:

For object-level authorization, verify that the authenticated user is allowed to access the specific record.

```python
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404
from .models import ProfileNote

@login_required
def note_detail(request, pk):
    note = get_object_or_404(ProfileNote, pk=pk)
    if note.owner_id != request.user.pk and not request.user.is_superuser:
        return HttpResponseForbidden("Not permitted for this object.")
    return JsonResponse({"id": note.pk, "text": note.text})
```

### Rate Limiting:

Rate-limit sensitive operations in addition to authentication and permission checks.

- Function-based Views (FBV) — secure export:

```python
# customer/views.py
from django.contrib.auth.decorators import login_required, permission_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from did_djcore.auth.rate_limit import ip_key, rate_limit

@login_required
@permission_required("customer.export_profilenote", raise_exception=True)
@require_POST
@rate_limit(ip_key, "3/m", methods=["POST"])
def export_report(request):
    return JsonResponse({"status": "queued"})
```

### FBV urls:

```python
# customer/urls.py — add to the existing urlpatterns from the sample app
from django.urls import path
from . import views
urlpatterns = [
    path("", views.index, name="index"),
    path("notes/<int:pk>/", views.note_detail, name="note-detail"),
    path("review-notes/", views.review_notes, name="review-notes"),
    path("export/", views.export_report, name="export"),
]
```

CBV (Class-based Views):

### Login Required:

```python
# views.py

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "customer/index.html"

```

### Role Required:

```python
from did_djcore.auth.decorators import role_required
from django.utils.decorators import method_decorator
from django.views.generic import TemplateView

@method_decorator(role_required("manager"), name="dispatch")
class ModerationView(TemplateView):
    template_name = "customer/index.html"
```

### Permission Required Mixin:

```python
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404
from django.views import View
from .models import ProfileNote

class ReviewView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "customer.review_profilenote"
    raise_exception = True
    def get(self, request):
        return JsonResponse({"count": ProfileNote.objects.count()})

class NoteDetailView(LoginRequiredMixin, View):
    def get(self, request, pk):
        note = get_object_or_404(ProfileNote, pk=pk)
        if note.owner_id != request.user.pk and not request.user.is_superuser:
            return HttpResponseForbidden("Not permitted for this object.")
        return JsonResponse({"id": note.pk, "text": note.text})
```

Rate Limiting

- CBV — secure export

```python
from django.contrib.auth.decorators import login_required, permission_required
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.http import require_POST
from did_djcore.auth.rate_limit import ip_key, rate_limit

class ExportReportView(View):
    @method_decorator(login_required)
    @method_decorator(permission_required("customer.export_profilenote", raise_exception=True))
    @method_decorator(require_POST)
    @method_decorator(rate_limit(ip_key, "3/m", methods=["POST"]))
    def dispatch(self, request, *args, **kwargs):
        return JsonResponse({"status": "queued"})
```

### CBV Urls:
```python
# customer/urls.py — append these to urlpatterns with the matching imports
from .views import DashboardView, ExportReportView, ModerationView, NoteDetailView, ReviewView

urlpatterns += [
    path("cbv/dashboard/", DashboardView.as_view()),
    path("cbv/moderation/", ModerationView.as_view()),
    path("cbv/notes/<int:pk>/", NoteDetailView.as_view()),
    path("cbv/review-notes/", ReviewView.as_view()),
    path("cbv/export/", ExportReportView.as_view()),
]
```


Logout:

```html
<!-- From path('auth/', include('did_djcore.auth.urls')), -->
<form method="post" action="/auth/logout/">
    {% csrf_token %}
    <button type="submit">Log out</button>
</form>
```

Verify the flow with `py manage.py check`, `py manage.py migrate`, and the
browser: register a public role, confirm the new user is inactive, follow the
email's trusted-origin activation link, then sign in. GET on the resend page
sends no email; a valid POST gives the same public response for known and
unknown accounts, and repeated POSTs eventually return 429. A POST to login
or logout without a CSRF token is rejected. A protected customer page redirects
anonymous users to login and denies an authenticated user with the wrong role.
For production, run `py manage.py check --deploy` after configuring real
database, Redis, SMTP, HTTPS, and proxy values.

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
