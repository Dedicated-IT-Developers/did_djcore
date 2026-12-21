# did-djcore — API-based Authentication

This guide contains the **API-based authentication implementation** for `did-djcore`. It assumes the general Django project setup in `README.md` has already been completed.

> **Configuration authority:** [CONFIGURATION.md](CONFIGURATION.md) defines
> the package defaults and combined package/DRF rate-limit profile.

Browser examples below illustrate the API exchange. Their `sessionStorage`
demo remains readable by injected scripts; a production browser should use a
backend-for-frontend or the package's CSRF-protected session flow where
practical. Never embed a server API key in browser JavaScript.


> **Flow:** General setup → API URL configuration → authentication UI → CSP events → registration → password/reset templates → authenticated profile → role portal → security/rate limiting → production environment → permissions.

# Installations:

Complete the general project foundation first, then return here for the API-specific configuration.

open: README.md

Start with this `.env` in the consuming project. The model in the main guide
defines `customer` and `applicant` as possible public choices. Process
environment values override `.env`; explicit Django settings assigned after
the package import override the built result. Set feature flags such as
`CORE_ENABLE_API`, `CORE_ENABLE_CORS`, and `CORE_ENABLE_API_KEYS` before the
package import so their installed apps, middleware, and DRF classes are built
consistently. Editing `CORE_CONFIG` afterward does not rebuild those classes.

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
CORE_PUBLIC_ORIGIN=http://localhost:8000
AUTH_VERIFY_HOURS=24
AUTH_RESET_SECONDS=3600
AUTH_PUBLIC_REGISTRATION_ENABLED=true
PASSWORD_MIN_LENGTH=12
CORE_ENABLE_API=true
CORE_ENABLE_API_KEYS=false
JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=1
JWT_ALGORITHM=HS256
# Optional separate signing secret; SECRET_KEY is used when omitted.
JWT_SIGNING_KEY=
API_PUBLIC_RATE=100/min
API_AUTHENTICATED_RATE=1000/min
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
CORE_ENABLE_RATE_LIMITING=true
CORE_ENABLE_REDIS=false
CORE_REDIS_REQUIRED=false
REDIS_URL=redis://127.0.0.1:6379/1
# Enable only for a separate browser origin, with an exact allow-list.
CORE_ENABLE_CORS=false
CORS_ALLOWED_ORIGINS=
CORE_CORS_ALLOW_CREDENTIALS=false
CSRF_TRUSTED_ORIGINS=
CORE_TRUST_PROXY=false
CORE_TRUSTED_PROXY_CIDRS=
# Dev/test console mail; production SMTP requires EMAIL_HOST.
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST=
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_USE_SSL=false
EMAIL_TIMEOUT=10
DEFAULT_FROM_EMAIL=webmaster@localhost
```

To expose the role field on public registration, set
`ALLOW_ROLE_ON_REGISTRATION=true` and retain only safe values in
`ROLES_ON_REGISTRATION`. Never include `admin`, `manager`, staff, or any
privileged role. Invalid values or missing model choices cause `core.E009`.
Activation and reset email links use `CORE_PUBLIC_ORIGIN`, never the request
Host. For production, use the complete `.env` near the end of this guide.


### on settings.py  add:
```python
# The consuming application provides this browser page.
LOGIN_URL = "/login/"
```

so:
```python
from did_djcore import *  # Package loads the project-root .env  # noqa: E402,F403

INSTALLED_APPS += ["users"]  # noqa: F405

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = "config.asgi.application"

LOGIN_URL = "/login/"

STATICFILES_DIRS = [BASE_DIR / "static"]  # create static/ first

```

# urls.py:

Add the package's browser authentication routes and API authentication routes to the project URL configuration.

config/urls.py

```python
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # Required for activation/password-reset links.
    path("auth/",include("did_djcore.auth.urls"),),
    # Package JWT/API authentication.
    path("api/auth/",include("did_djcore.auth.api_urls"),),
    # Users app pages
    path("", include("users.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
```

# Create API-based Authentication User Interface (own login/register UI):

The UI pages below act as the browser-facing layer, while authentication itself is performed through the package's API endpoints.

### users/views.py

```python
from django.shortcuts import render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers
from did_djcore.auth.api_keys import APIKeyScopePermission
from did_djcore.auth.config import registration_role_choices
from .models import CustomUser
# -------------------- PAGE ------------------------------
# Login Page
def login_view(request):
    # UI only: POST /api/auth/login/ performs authentication.
    return render(request, 'users/login.html')
def register_view(request):
    return render(request, 'users/register.html', {
        'registration_roles': registration_role_choices(),
    })
def profile_view(request):
    # UI only: the API below protects the data.
    return render(request, 'users/profile.html')
# --------------------- API ------------------------------
# Used only by authenticated user (view profile, update profile, update password)
# Login, Register, Forgot password APIs is already included on package urls (path('api/auth/', include('did_djcore.auth.api_urls')),)
# --------------------------------------------------------
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ("first_name", "last_name", "email")
        read_only_fields = ("email",)
class ProfileAPIView(APIView):
    # Explicit permission lists must retain the API-key scope gate.
    # No api_key_scopes means API keys cannot access this account endpoint.
    permission_classes = [IsAuthenticated, APIKeyScopePermission]
    def get(self, request):
        return Response(ProfileSerializer(request.user).data)
    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
```

### create users/urls.py

```python
from django.urls import path
from .views import ProfileAPIView, login_view, profile_view, register_view
urlpatterns = [
    path("login/", login_view, name="login"), # login page
    path("register/", register_view, name="register"), # register page
    path("profile/", profile_view, name="profile"), # profile page
    path("api/profile/", ProfileAPIView.as_view(), name="api-profile"), # API for update profile or password
]
```
## Login page

The login page collects credentials and sends them to the API. The access and refresh tokens are then used by the authenticated browser flow.

The API returns the same `invalid_credentials` response for wrong passwords
and inactive accounts. Keep client-side error handling generic; distinguishing
inactive users would disclose account existence.

### templates\users\login.html

```html
<form class="auth-form" id="loginForm">
  <h2>Sign in</h2>
  <p class="sub" id="output">Enter your credentials to continue</p>
  <div class="field">
    <label for="email">Email address</label>
    <input id="email" type="email" placeholder="you@school.edu" required />
  </div>
  <div class="field">
    <label for="password">Password</label>
    <div class="password-wrap">
      <input id="password" type="password" placeholder="••••••••" required minlength="6" />
      <button type="button" id="togglePassword">Show</button>
    </div>
  </div>
  <div>
    <a href="/auth/password-reset/" class="text-sm">
        Forgot password?
    </a>
  </div>
  <button type="submit" id="loginBtn">Sign in</button>
  <p>
      Don't have an account?
      <a href="/register/">
          Create account
      </a>
  </p>
</form>
{% load static %}
<script src="{% static 'csp-events.js' %}"></script>
<script src="{% static 'api-login.js' %}"></script>
```

### static/api-login.js

```javascript
document.getElementById("loginForm").addEventListener("submit", async function(e) {
    e.preventDefault();
    const btn = document.getElementById('loginBtn');
    btn.disabled = true;
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;
    try {
        // from: path('api/auth/', include('did_djcore.auth.api_urls')),
        const response = await fetch("/api/auth/login/", {
                method: "POST",
                headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email,
                password: password
            })
        });
        const data = await response.json();
        // Save token if success
        if (data.access) {
            sessionStorage.setItem("access_token", data.access);
            sessionStorage.setItem("refresh_token", data.refresh);
            btn.textContent = 'Signing in...';
            // Use for redirects
            const roleRoutes = {
                admin: '/dashboard/',
                manager: '/manager/',
                officer: '/officer/',
                cashier: '/cashier/',
                customer: '/customer/'
            };
            // own API enpoints (users/urls.py)
            const profile = await fetch("/api/auth/profile/", {
            method: "GET",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${data.access}`
            }
            });
            if (!profile.ok) {
                sessionStorage.removeItem("access_token");
                sessionStorage.removeItem("refresh_token");
                document.getElementById("output").textContent = "Profile could not be loaded.";
                btn.disabled = false;
                return;
            }
            const user = await profile.json();
            const route = roleRoutes[user.role] || '/forbidden/';
            window.location.href = route;
        } else {
            if (response.status === 403 || data.error === 'forbidden') {
                document.getElementById("output").textContent = "Access denied. Please contact support.";
                btn.disabled = true;
            } else {
                document.getElementById("output").textContent = "Login failed. Please check your credentials.";
                btn.disabled = false;
            }
        }
    } catch (error) {
        document.getElementById("output").textContent = "Unable to connect to the server.";
    }
});
```


### CSP events (keep JavaScript in external files)
- create static\csp-events.js

```javascript
document.getElementById("togglePassword")?.addEventListener("click", () => {
    const field = document.getElementById("password");
    field.type = field.type === "password" ? "text" : "password";
});
```

For a separate React/Vite, Vue, or plain-JavaScript frontend, choose one
`API_BASE_URL`, for example `http://localhost:8000`. Set
`CORE_ENABLE_CORS=true` and
`CORS_ALLOWED_ORIGINS=http://localhost:5173` for a Vite frontend (or its exact
Vue origin). Production requires HTTPS origins. The middleware answers allowed
preflight requests under `/api/` and permits `Authorization` and
`Content-Type` headers; it never reflects unlisted origins. A plain `fetch`
helper works in any of those frameworks:

```javascript
const API_BASE_URL = "http://localhost:8000"; // use your deployed HTTPS origin in production
async function apiGet(path, accessToken) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        headers: { Authorization: `Bearer ${accessToken}` },
    });
    if (!response.ok) throw new Error(`API request failed (${response.status})`);
    return response.json();
}
// React/Vite: call apiGet in an event handler or effect.
// Vue: call apiGet in a method or mounted hook.
```

Bearer requests do not need browser cookies. If an application instead uses
session cookies for `/api/`, set `CORE_CORS_ALLOW_CREDENTIALS=true` only for
the exact trusted origin, add it to `CSRF_TRUSTED_ORIGINS`, fetch an
application-owned CSRF token, and send `credentials: "include"` plus
`X-CSRFToken` on unsafe requests. The package's `/auth/` browser views are
not CORS endpoints. For a truly cross-site cookie flow over HTTPS, configure
both cookie SameSite settings to `None`; keep CSRF middleware. Avoid putting
JWTs in URLs, `localStorage`, logs, or server-rendered HTML.

## Registration Page

The registration page submits account information to the API and reports validation or registration results to the user.

The package already provides `RegisterSerializer` (email, first name, last
name, password, and the conditional role `ChoiceField`), `RegisterAPIView`,
and the `/api/auth/register/` URL in `auth/api_urls.py`. The view calls the
shared `register_user` service, which validates the submitted role against
`ROLES_ON_REGISTRATION` again. With the example model, set
`ALLOW_ROLE_ON_REGISTRATION=true` to let users choose `customer` or
`applicant`; the model's `admin` choice stays unavailable to public callers.
These are package components, so the consuming application only includes
`path("api/auth/", include("did_djcore.auth.api_urls"))`.

```http
POST /api/auth/register/
Content-Type: application/json

{"email":"new@example.com","first_name":"New","last_name":"User","password":"a-valid-long-password","role":"customer"}
```

Success is HTTP 201 with
`{"message":"Registration successful. Check your email to activate your account."}`.
An unlisted role such as `admin` returns HTTP 400
`{"error":"validation_error"}` and creates no user. When role selection is
disabled, omit `role`; a forged role is ignored and `AUTH_DEFAULT_ROLE` is
assigned. Password validation occurs on the server; do not rely on the HTML
minimum alone.

`AUTH_PUBLIC_REGISTRATION_ENABLED=false` makes this API endpoint and the
package session registration view return 404. It defaults to `true` for
compatibility and does not disable trusted service calls from consumer code.
`AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` applies only to the package's browser
resend form because no API resend endpoint is included.

### templates\users\register.html

```html
<form class="auth-form"id="registerForm">
    <h2>Create account</h2>
    <p class="sub"id="output">
        Enter your information to register
    </p>
    <div class="field">
        <label for="first_name">First name</label>
        <input id="first_name"type="text"required>
    </div>
    <div class="field">
        <label for="last_name">Last name</label>
        <input id="last_name"type="text"required>
    </div>
    <div class="field">
        <label for="email">Email address</label>
        <input id="email"type="email"placeholder="you@school.edu"required>
    </div>
    <div class="field">
        <label for="password">Password</label>
        <input id="password"type="password"minlength="12"required>
    </div>
    <div class="field">
        <label for="password2">Confirm password</label>
        <input id="password2"type="password"minlength="12"required>
    </div>
    {% if registration_roles %}
    <div class="field">
        <label for="role">Role</label>
        <select id="role" required>
            {% for value, label in registration_roles %}
            <option value="{{ value }}">{{ label }}</option>
            {% endfor %}
        </select>
    </div>
    {% endif %}
    <button
        type="submit"
        class="btn btn-primary csp-inline-70"
        id="registerBtn">
        Create account
    </button>
    <p class="text-sm text-muted mt-3 csp-inline-71">
        Already have an account?
        <a href="/login/">Sign in</a>
    </p>

</form>

{% load static %}
<script src="{% static 'csp-events.js' %}"></script>
<script src="{% static 'api-register.js' %}"></script>
```

### static\api-register.js

```javascript
document.getElementById("registerForm").addEventListener("submit", async function(e) {
    e.preventDefault();
    const btn =document.getElementById("registerBtn");
    const output =document.getElementById("output");
    const first_name =document.getElementById("first_name").value.trim();
    const last_name =document.getElementById("last_name").value.trim();
    const email =document.getElementById("email").value.trim();
    const password =document.getElementById("password").value;
    const password2 =document.getElementById("password2").value;
    const roleField = document.getElementById("role");

    if (password !== password2) {
        output.textContent ="Passwords do not match.";
        return;
    }
    btn.disabled = true;
    btn.textContent ="Creating account...";

    try {
        // from: path('api/auth/', include('did_djcore.auth.api_urls')),
        const response =
            await fetch(
                "/api/auth/register/",
                {
                    method: "POST",
                    headers: {
                        "Content-Type":"application/json"
                    },
                    body: JSON.stringify({
                        first_name,
                        last_name,
                        email,
                        password,
                        ...(roleField ? { role: roleField.value } : {})
                    })
                }
            );
        const data =await response.json();
        if (response.ok) {
            output.textContent =data.message ||"Registration successful. Please check your email.";
            output.classList.add("is-success");
            btn.textContent ="Registration successful";
            return;
        }
        output.textContent = data.error === "rate_limited"
            ? "Too many attempts. Please try later."
            : "Registration could not be completed. Check your details.";
        btn.disabled = false;
        btn.textContent ="Create account";
    }
    catch (error) {
        console.error(error);
        output.textContent ="Unable to connect to the server.";
        btn.disabled = false;
        btn.textContent ="Create account";
    }
});

```

If the application needs an extra registration rule, replace this one route
with an application-owned serializer and view. For example, require an
accepted terms checkbox while retaining package role validation, registration
service, rate limits, and neutral success response:

```python
# users/register_api.py — optional consuming application override
from django.core.exceptions import ValidationError
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from did_djcore.auth.api import RegisterSerializer
from did_djcore.auth.config import core_config, registration_role_field, registration_roles_enabled
from did_djcore.auth.rate_limit import consume, ip_key
from did_djcore.auth.services import register_user
from did_djcore.auth.throttling import RegisterRateThrottle

class TermsRegisterSerializer(RegisterSerializer):
    terms_accepted = serializers.BooleanField()

    def validate_terms_accepted(self, value):
        if not value:
            raise serializers.ValidationError("Accept the terms to continue.")
        return value

class TermsRegisterAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]

    def post(self, request):
        if not consume(ip_key(request), core_config("CORE.AUTH_REGISTER_RATE", "5/m"))[0]:
            return Response({"error": "rate_limited"}, status=429)
        serializer = TermsRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = dict(serializer.validated_data)
        values.pop("terms_accepted")
        role = values.pop(registration_role_field(), None) if registration_roles_enabled() else None
        try:
            register_user(request=request, registration_role=role, **values)
        except (ValueError, ValidationError):
            return Response({"error": "validation_error"}, status=400)
        return Response({"message": "Registration successful. Check your email to activate your account."}, status=201)
```

Add `path("api/auth/register/", TermsRegisterAPIView.as_view())` before the
package `api/auth/` include in `config/urls.py`. Add a required terms checkbox
to the application's registration template and include
`terms_accepted: document.getElementById("terms_accepted").checked` in its
JSON request. The package `RegisterAPIView` constructs its own serializer;
setting a `serializer_class` attribute on it does not replace that behavior.

### Authentication done!

### Optional server API keys

For confidential server-to-server or controlled device integrations, set
`CORE_ENABLE_API_KEYS=true` alongside `CORE_ENABLE_API=true` and install the
`[api]` or `[full]` extra. Then run `python manage.py migrate` to create the
package `APIKey` table. The feature is disabled by default; it does not add a
management UI or issuance endpoint. Provision a key only in trusted server
code, capture its plaintext value once in a secret manager, and never put it
in a browser bundle, URL, cookie, or log:

```python
# Run in a trusted Django shell or provisioning job, not in a public view.
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.utils import timezone
from did_djcore.auth.api_keys import create_api_key

owner = get_user_model().objects.get(email="service@example.com")
record, one_time_value = create_api_key(
    user=owner,
    name="records integration",
    scopes=["records:read"],
    expires_at=timezone.now() + timedelta(days=30),
)
# Transfer one_time_value once to a secret manager; only its hash is stored.
```

The consuming application must explicitly opt a DRF endpoint into scopes:

```python
# records/views.py — consuming application endpoint
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from did_djcore.auth.api_keys import APIKeyScopePermission

class RecordsAPIView(APIView):
    permission_classes = [IsAuthenticated, APIKeyScopePermission]
    api_key_scopes = ("records:read",)

    def get(self, request):
        return Response({"result": "records available"})
```

```python
# config/urls.py — add to urlpatterns
from records.views import RecordsAPIView
urlpatterns += [path("api/records/", RecordsAPIView.as_view())]
```

The trusted client sends `GET /api/records/` with
`Authorization: ApiKey <one_time_value>`. The package authenticates the
active owner, updates `last_used_at`, and requires every declared scope.
Invalid, expired, revoked, or inactive-owner keys return HTTP 401
`{"error":"authentication_failed"}`; a valid key missing a required scope
returns HTTP 403 `{"error":"permission_denied"}`. Package profile, account,
logout, password, and admin endpoints do not opt in to key access. The
authenticated API throttle identifies each key separately by public key
identifier. An application view that replaces `permission_classes` must keep
`APIKeyScopePermission`; omitting it could unintentionally accept any valid
key owned by that user.

```python
# Trusted application code after loading the APIKey record.
from did_djcore.auth.api_keys import rotate_api_key
replacement, replacement_value = rotate_api_key(record)  # revokes old key atomically
# Deliver replacement_value through a secret manager, then discard plaintext.
replacement.revoke()  # immediately denies subsequent use
```

Rotation preserves the owner, scopes, name, and existing expiry unless a new
future expiry is passed. Prefer overlapping keys during planned client
rollovers: create a second key, switch the client, then revoke the first.
Browser users should use JWT or a CSRF-protected session instead.

### Password reset and change

The included browser pages handle reset links. The package API also provides
`POST /api/auth/password-reset/` with `{"email":"new@example.com"}` and a
generic HTTP 200 response
`{"message":"If the email exists, a reset link has been sent."}`.
`POST /api/auth/password-reset-confirm/<uidb64>/<token>/` accepts
`{"password":"a-new-valid-password"}`; an invalid/expired token returns
HTTP 400 `{"error":"invalid_or_expired_token"}`. An authenticated user can
POST `{"current_password":"...","new_password":"..."}` to
`/api/auth/change-password/` with a Bearer token. Password security changes
revoke older JWTs through the package's configured token checks.

### If you want to override the browser templates:
create `templates\core_auth\password_reset_request.html`, and `password_reset_confirm.html`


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

### For email template:
### templates\core_auth\email\activation.html
```html
    <h2>Activate your account</h2>
    <p>Hello {{ user.first_name|default:user.email }},</p>
    <p>Use the following link to activate your account:</p>
    <p><a href="{{ activation_link }}">{{ activation_link }}</a></p>
```
### templates\core_auth\email\password_reset.html
```html
<h2>Reset your password</h2>
<p>Hello {{ user.first_name|default:user.email }},</p>
<p>Use the following link to set a new password:</p>
<p><a href="{{ reset_link }}">{{ reset_link }}</a></p>
```

The package also renders `templates/core_auth/email/activation.txt` and
`password_reset.txt` as the plain-text parts of each message. Override both
formats together, retaining `activation_link` or `reset_link`. Development
defaults to console mail. In production, configure SMTP with
`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, `EMAIL_HOST`,
`EMAIL_PORT`, `EMAIL_USER`, `EMAIL_PASSWORD`, `DEFAULT_FROM_EMAIL`, and exactly
one of `EMAIL_USE_TLS=true` or `EMAIL_USE_SSL=true`. The selected SMTP backend
requires a host; `EMAIL_TIMEOUT` must be 1–120 seconds. Keep mail credentials
outside source control.

### Activation and resend after API registration

Package registration creates an inactive user and a `PendingActivation` row.
Its email points to `/auth/activate/<uidb64>/<token>/` on
`CORE_PUBLIC_ORIGIN`; the browser route activates and redirects to login.
`AUTH_VERIFY_HOURS` (default 24) controls expiry. The package also exposes
`GET /api/auth/activate/<uidb64>/<token>/`: a valid token returns HTTP 200
`{"message":"Account activated."}`, and an expired/invalid token returns
HTTP 400 `{"error":"invalid_or_expired_token"}`. Check database `is_active`
to verify activation, not only the redirect. Package activation sets only
`is_active`; it does not set a consumer field such as `is_email_verified`,
assign a role, or enforce organization invitation policy.

The package's resend route is a **browser form**, `GET/POST
/auth/activation/resend/`, with CSRF protection. Its POST body is form data
`email=new@example.com`; it redirects to the same page and displays the same
neutral message for eligible and ineligible addresses. GET sends no mail.
Only an inactive account with package pending state is eligible. POSTs are
limited by `AUTH_ACTIVATION_RESEND_RATE` (default `3/h`) and return 429 with
`Retry-After` when blocked. The package does **not** expose a JSON resend
endpoint. If a separate frontend needs one, add this application-owned view:

```python
# users/resend_api.py — consuming application code
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from did_djcore.auth.config import core_config
from did_djcore.auth.rate_limit import consume
from did_djcore.auth.services import resend_activation
from did_djcore.auth.throttling import RegisterRateThrottle

class ResendSerializer(serializers.Serializer):
    email = serializers.EmailField()

class ActivationResendAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]  # additional per-IP API limit

    def post(self, request):
        serializer = ResendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        allowed, retry_after = consume(
            f"email:{email}", core_config("CORE.AUTH_ACTIVATION_RESEND_RATE", "3/h")
        )
        if not allowed:
            return Response({"error": "rate_limited"}, status=429,
                            headers={"Retry-After": str(retry_after)})
        resend_activation(request=request, email=email)
        return Response({"message": "If this email belongs to an account awaiting activation, an activation email will be sent."})
```

```python
# config/urls.py — put this before the package's api/auth/ include
from users.resend_api import ActivationResendAPIView
urlpatterns.insert(0, path("api/auth/activation/resend/", ActivationResendAPIView.as_view()))
```

Then `POST /api/auth/activation/resend/` with JSON
`{"email":"new@example.com"}` returns HTTP 200 with the same message
regardless of account eligibility. The application-owned endpoint above also
returns 400 `{"error":"validation_error"}` for malformed email and 429
`{"error":"rate_limited"}` when limited. Keep this neutral response if you
customize the view; never expose whether an address exists or log token URLs.

### Inviting a pre-created API user to set a password

For an application-owned invitation, create an inactive user with an unusable
password and call `send_initial_password_setup(request, user, api=True)`.
The email links to `GET/POST /api/auth/invitation/set-password/<uid>/<token>/`.
GET confirms the capability link; POST JSON `{"password":"..."}` validates
the password, sets it, activates the account, and consumes the invitation. A
replay or expired link returns HTTP 400. The link age is `AUTH_VERIFY_HOURS`
(24 hours by default). This trusted service does not set custom verification
fields, choose roles, or enforce tenant policy. See
[README-HYBRID.md](README-HYBRID.md) for the complete provisioning example,
including the session-form option. API setup attempts are limited per
invitation by DRF's `API_RESET_RATE` and per source IP by `API_PUBLIC_RATE`;
configure both for legitimate shared-network use.

## Profile Page (Authenticated)

The authenticated profile flow centralizes access-token handling, refresh behavior, logout, profile updates, and password changes.

### Create centralized API Request & Refresh

### static\api-refresh-logout.js
```javascript
function getAccessToken() {return sessionStorage.getItem("access_token");}
function getRefreshToken() {return sessionStorage.getItem("refresh_token");}
function forceLogout() {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
    window.location.href = "/login/";
}
async function logout() {
    try {
        const access = getAccessToken();
        const refresh = getRefreshToken();
        if (access && refresh) {
            // from: path('api/auth/', include('did_djcore.auth.api_urls')),
            await fetch("/api/auth/logout/",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${access}`
                    },body: JSON.stringify({refresh: refresh})
                }
            );
        }
    }
    catch (error) {console.error("Logout request failed.");}
    finally {forceLogout();}
}
async function refreshAccessToken() {
    const refresh =getRefreshToken();
    if (!refresh) {await logout();return false;}
    try {
        // from: path('api/auth/', include('did_djcore.auth.api_urls')),
        const response = await fetch("/api/auth/refresh/",
            {
                method: "POST",
                headers: {
                    "Content-Type":
                    "application/json"
                },
                body: JSON.stringify({refresh})
            }
        );
        if (!response.ok) {await logout();return false;}
        const data =await response.json();
        sessionStorage.setItem("access_token",data.access);
        if (data.refresh) {
            sessionStorage.setItem("refresh_token",data.refresh);
        }
        return true;
    } catch {
        await logout();
        return false;
    }
}
async function apiRequest(url,options = {}) {
    let access =getAccessToken();
    options.headers = {
        ...(options.headers || {}),
        Authorization:`Bearer ${access}`
    };
    let response =await fetch(url,options);
    if (response.status === 401) {
        const refreshed =await refreshAccessToken();
        if (!refreshed) {return null;}
        access =getAccessToken();
        options.headers = {
            ...(options.headers || {}),
            Authorization:`Bearer ${access}`
        };
        response =await fetch(url,options);
    }
    return response;
}
async function apiDownload(url, filename) {
    const response = await apiRequest(url);
    if (!response || !response.ok) {throw new Error("Download failed.");}
    const blob = await response.blob();
    const objectUrl = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(objectUrl);
};
//Logout button event
document.getElementById("logoutBtn").addEventListener("click", async function() {
    if (!confirm("Are you sure you want to logout?")) {return;}
    await logout();
});
```

### templates\users\profile.html

```html
<button id="logoutBtn" class="btn btn-primary" type="button">Logout</button>

<div>
  <div class="card mb-3" id="info">
    <div class="card-header"><h3>Account Information</h3></div>
    <div class="grid grid-2">
      <div class="field"><label>First Name</label><input type="text" id="profileFirstName" /></div>
      <div class="field"><label>Last Name</label><input type="text" id="profileLastName" /></div>
      <div class="field"><label>Email</label><input id="profileEmailInput" type="email" readonly /></div>
    </div>
    <div class="right"><button class="btn btn-primary" id="saveProfileBtn" type="button">Save Changes</button></div>
    <p id="profileMessage" role="status"></p>
  </div>
  <div class="card mb-3" id="password">
    <h3>Change Password</h3>
    <div class="field">
        <label>Current Password</label>
        <input id="currentPassword"type="password"required/>
    </div>
    <div class="grid grid-2">
        <div class="field">
            <label>New Password</label>
            <input id="newPassword"type="password"minlength="12"required/>
        </div>
        <div class="field">
            <label>Confirm</label>
            <input id="confirmPassword"type="password"minlength="12"required/>
        </div>
    </div>
    <div class="right">
        <button id="changePasswordBtn" class="btn btn-primary" type="button">Update Password</button>
    </div>
    <p id="passwordMessage"></p>
  </div>
</div>
{% load static %}
<script src="{% static 'csp-events.js' %}"></script>
<script src="{% static 'api-refresh-logout.js' %}"></script>
<script src="{% static 'api-profile.js' %}"></script>
```

### static\api-profile.js

```javascript
document.addEventListener("DOMContentLoaded", async () => {
    // own API: users/urls.py
    const response = await apiRequest("/api/profile/");
    if (!response || !response.ok) return;
    const profile = await response.json();
    document.getElementById("profileFirstName").value = profile.first_name || "";
    document.getElementById("profileLastName").value = profile.last_name || "";
    document.getElementById("profileEmailInput").value = profile.email || "";

});

document.addEventListener("click", async (event) => {
    if (event.target.id !== "saveProfileBtn") return;
    // own API: users/urls.py
    const response = await apiRequest("/api/profile/", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ first_name: document.getElementById("profileFirstName").value.trim(),
                            last_name: document.getElementById("profileLastName").value.trim(),
                            email: document.getElementById("profileEmailInput").value }),
    });
    document.getElementById("profileMessage").textContent =
        response && response.ok ? "Profile updated." : "Profile could not be updated.";
});


```
Change Password JS:
```javascript
document.addEventListener("DOMContentLoaded", function () {
    const button = document.getElementById("changePasswordBtn");
    if (!button) {
        return;
    }
    button.addEventListener("click", async function () {
        const currentPassword = document.getElementById("currentPassword").value;
        const newPassword = document.getElementById("newPassword").value;
        const confirmPassword = document.getElementById("confirmPassword").value;
        const message = document.getElementById("passwordMessage");
        if (newPassword !== confirmPassword) {
            message.textContent = "New passwords do not match.";
            return;
        }
        button.disabled = true;
        // from: path('api/auth/', include('did_djcore.auth.api_urls')),
        const response = await apiRequest(
            "/api/auth/change-password/",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    current_password: currentPassword,
                    new_password: newPassword
                })
            }
        );
        if (response && response.ok) {
            forceLogout();
            return;
        }
        message.textContent = "Password could not be changed.";
        button.disabled = false;
    });
});
```

# User Portal (Each Role)

After authentication, role-based routes can expose separate portals. The following example keeps the original Customer flow and security layer.

Note: redirects is on Login JS

## Customer
- create app `customers`

`py manage.py startapp customers`

## customers/views.py

```python
from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
# security layer
from rest_framework.permissions import IsAuthenticated
from did_djcore.auth.permissions import role_permission
from did_djcore.auth.api_keys import APIKeyScopePermission

# Create your views here.
def customers_dashboard_view(request):
    # UI template
    return render(request, 'customers/customers.html')

# API
class CustomersDashboardAPIView(APIView):
    permission_classes = [
        IsAuthenticated,
        APIKeyScopePermission,  # no scopes declared: server keys cannot enter
        role_permission("customer"),
    ]

    def get(self, request):
        return Response({"result": "Customers Dashboard"})
```

### Security
use this to secure APIs
```python
permission_classes = [
    IsAuthenticated,
    APIKeyScopePermission,
    role_permission("customer"),
]
```

### Create urls.py

- customers\urls.py

```python
from django.urls import path
from .views import CustomersDashboardAPIView, customers_dashboard_view
urlpatterns = [
    # ----------------------------------------------------
    # Pages
    # ----------------------------------------------------
    path('customer/', customers_dashboard_view, name='customer'),
    # ----------------------------------------------------
    # APIs
    # ----------------------------------------------------
    path("api/customer/",CustomersDashboardAPIView.as_view(),name="api-customer",),
]
```

Activate urls

### on `config\urls.py` add:
```python
# Customers app
path("", include("customers.urls")),
```

### templates/customers/customers.html

```html
<button id="logoutBtn" class="btn btn-primary" type="button">Logout</button>
<a href="/profile/">Profile</a>
<h1>Customer dashboard</h1>
<p id='result'></p>
{% load static %}
<script src="{% static 'csp-events.js' %}"></script>
<script src="{% static 'api-refresh-logout.js' %}"></script>
<script src="{% static 'api-customer.js' %}"></script>
```

### static\api-customer.js

```javascript
const API = {
    LIST: "/api/customer/", // customers/urls.py
}
document.addEventListener("DOMContentLoaded", () => {
    loadCustomers();
});
async function loadCustomers() {
    // NOTE: await apiRequest() is the centralized API request from api-refresh-logout.js
    const response = await apiRequest(
        API.LIST
    );
    if (!response || !response.ok) {
        document.getElementById("result").textContent = "Unable to load customer data.";
        return;
    }
    const result = await response.json();
    document.getElementById('result').textContent = result.result;
}
```

---

# Other security

Use rate limiting and authentication/permission checks as application-level controls for sensitive operations such as exports.

- UserRateThrottle
- Rate Limiting

## UserRateThrottle & Rate Limiting

```python
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView
from did_djcore.auth.api_keys import APIKeyScopePermission

class ExportThrottle(UserRateThrottle):
    scope = "report_export" # rate is set on .env

class ExportAPIView(APIView):
    permission_classes = [IsAuthenticated, APIKeyScopePermission]
    throttle_classes = [ExportThrottle]
    def post(self, request):
        return Response({"status": "queued"}, status=202)
```

in your settings:

```python
# config/settings.py, after importing package settings: preserve its defaults.
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["report_export"] = "5/hour"
```

Add `path("api/export/", ExportAPIView.as_view())` to the consuming
application's URL configuration. Keep authentication and permission checks in
the view; a throttle is an additional control.

---

# Example production .env

Use production secrets and infrastructure values through a secret manager or equivalent deployment mechanism rather than committing real credentials to source control.

```env
# Production reference: inject real values through a secret manager.
DJANGO_ENV=prod
SECRET_KEY=CHANGE-ME-SECRET-MANAGER
ALLOWED_HOSTS=example.com,www.example.com
CORE_PUBLIC_ORIGIN=https://example.com
DB_ENGINE=django.db.backends.postgresql
DB_NAME=coreapp
DB_USER=coreapp
DB_PASSWORD=CHANGE-ME
DB_HOST=postgres.internal
DB_PORT=5432
CORE_ENABLE_RATE_LIMITING=true
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
REDIS_URL=redis://redis.internal:6379/1
AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
AUTH_ROLE_FIELD=role
AUTH_DEFAULT_ROLE=customer
ALLOW_ROLE_ON_REGISTRATION=false
ROLES_ON_REGISTRATION=customer,applicant
AUTH_VERIFY_HOURS=24
AUTH_RESET_SECONDS=3600
CORE_ENABLE_API=true
API_PUBLIC_RATE=100/min
API_AUTHENTICATED_RATE=1000/min
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min
JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=1
JWT_SIGNING_KEY=CHANGE-ME-SEPARATE-JWT-KEY
CSRF_TRUSTED_ORIGINS=https://example.com
CORE_ENABLE_CORS=true
CORS_ALLOWED_ORIGINS=https://app.example.com
CORE_CORS_ALLOW_CREDENTIALS=false
CORE_ENABLE_API_KEYS=false
# Only the immediate controlled proxy address belongs here.
CORE_TRUST_PROXY=true
CORE_TRUSTED_PROXY_CIDRS=10.0.0.8/32
# Secure cookies matter for the included browser auth/admin routes.
SESSION_COOKIE_SAMESITE=Lax
CSRF_COOKIE_SAMESITE=Lax
SECURE_HSTS_SECONDS=31536000
# Opt in only after every covered subdomain is HTTPS-ready.
CORE_HSTS_INCLUDE_SUBDOMAINS=false
CORE_HSTS_PRELOAD=false
# Add only explicit approved external CSP sources. Wildcards and unsafe keywords fail validation.
CORE_CSP_CONNECT_SRC=https://api.example.com
CORE_CSP_IMG_SRC=https://images.example.com
# Structured JSON alternative:
# CORE_CSP_ADDITIONS={"font-src":["https://fonts.example.com"]}
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.net
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_USE_SSL=false
EMAIL_TIMEOUT=10
EMAIL_USER=no-reply@example.com
EMAIL_PASSWORD=CHANGE-ME
DEFAULT_FROM_EMAIL=no-reply@example.com
```

Install the PostgreSQL driver chosen by the application. The package requires
non-SQLite persistence, exact allowed hosts, HTTPS public origin, secure
cookies/redirect, HSTS, SMTP, and fail-closed Redis rate limiting in
production. Run `python manage.py check --deploy`, `python manage.py migrate`,
and `python manage.py collectstatic --noinput` in the deployment environment.
The package uses ordinary static storage in dev/test and WhiteNoise manifest
storage in production. Add `CORE_HSTS_INCLUDE_SUBDOMAINS=true` or
`CORE_HSTS_PRELOAD=true` only after verifying every affected host. A controlled
reverse proxy must sanitize/append forwarding headers; the package ignores
untrusted direct peers and resolves `X-Forwarded-For` from the trusted end.

If a library requires dynamic code evaluation, do not weaken the policy with
`'unsafe-eval'`. Use a CSP-compatible build or replace that library. Add only
the exact external origin the script is served from:
```env
CORE_CSP_SCRIPT_SRC=https://trusted-cdn.example.com
```

---

# Permission

- Permissions complement authentication and role checks. Use the appropriate Django or DRF permission mechanism for the resource and request type.

- DRF does not automatically map Django model permissions. That mapping is application-level: create a DRF permission calling `request.user.has_perm("users.review_profilenote")`. The package exception handler emits stable `validation_error`, `authentication_failed`, `permission_denied`, and `rate_limited` errors.

### DJANGO-LEVEL SECURITY Assign model permission:
Grant `Permission.objects.get(content_type__app_label="customers", codename="review_profilenote")` to a user in trusted admin code. Protect browser views with `@permission_required("customers.review_profilenote", raise_exception=True)`; template UI can use `{% if perms.customers.review_profilenote %}`. The server check remains required.

### Examples (this implementations are tested on Session-based Project):

#### Function-based Views (FBV)

This is consuming application code. Add the model, then run
`python manage.py makemigrations customers` and `python manage.py migrate`.

Example:
```python
# customers/models.py
from django.conf import settings
from django.db import models

class ProfileNote(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.CharField(max_length=200)
    class Meta:
        permissions = [("review_profilenote", "Can review profile notes")]
```

Protect with: `@permission_required("customers.review_profilenote", raise_exception=True)`

Example:
```python
# customers/views.py
from django.contrib.auth.decorators import permission_required
from django.http import JsonResponse
from .models import ProfileNote

@permission_required("customers.review_profilenote", raise_exception=True)
def review_notes(request):
    return JsonResponse({"count": ProfileNote.objects.count()})
```

Template UI can use: `{% if perms.customers.review_profilenote %}`.


Checking Data Owner:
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

#### Class-based Views (CBV):

Permission Required Mixin:

```python
# customers/views.py
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404
from django.views import View
from .models import ProfileNote

class ReviewView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "customers.review_profilenote"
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
