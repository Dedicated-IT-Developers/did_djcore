# did-djcore — API-based Authentication

This guide contains the **API-based authentication implementation** for `did-djcore`. It assumes the general Django project setup in `README.md` has already been completed.

> **Configuration authority:** Read [../CONFIGURATION.md](../CONFIGURATION.md)
> for defaults and the combined package/DRF rate-limit profile.


> **Flow:** General setup → API URL configuration → authentication UI → CSP events → registration → password/reset templates → authenticated profile → role portal → security/rate limiting → production environment → permissions.

# Installations:

Complete the general project foundation first, then return here for the API-specific configuration.

open: README.md


### on settings.py  add:
```python
# We uses our own JWT login page
LOGIN_URL = "/login/"
```

so:
```python
from did_djcore import *  # Package loads the project-root .env

INSTALLED_APPS += [
    'users',
]

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = "config.asgi.application"

# We uses our own JWT login page
LOGIN_URL = "/login/"

STATIC_URL = "static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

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
from .models import CustomUser
# -------------------- PAGE ------------------------------
# Login Page
def login_view(request):
    # Implement your login logic here
    return render(request, 'users/login.html')
def register_view(request):
    # Implement your registration logic here
    return render(request, 'users/register.html')
def profile_view(request):
    # Implement your profile logic here
    return render(request, 'users/profile.html')
# --------------------- API ------------------------------
# Used only by authenticated user (view profile, update profile, update password)
# Login, Register, Forgot password APIs is already included on package urls (path('api/auth/', include('did_djcore.auth.api_urls')),)
# --------------------------------------------------------
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ("first_name", "last_name", "email")
class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated] # Only authenticated users can access
    def get(self, request):
        return Response(ProfileSerializer(request.user).data) # Return the user's profile
    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data) # Update the user's profile
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get("email", request.user.email).lower() != request.user.email.lower():
            return Response({"detail": "Email changes are not supported here."}, status=400)
        serializer.save()
        return Response(serializer.data)
```

### create users/urls.py 

```python
from django.urls import path
from .views import *
urlpatterns = [
    path("login/", login_view, name="login"), # login page
    path("register/", register_view, name="register"), # register page
    path("profile/", profile_view, name="profile"), # profile page
    path("api/profile/", ProfileAPIView.as_view(), name="api-profile"), # API for update profile or password
]
```
## Login page

The login page collects credentials and sends them to the API. The access and refresh tokens are then used by the authenticated browser flow.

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
      <button type="button" data-csp-click="togglePw()">Show</button>
    </div>
  </div>
  <div >
    <label class="checkbox"><input type="checkbox" /> Remember me</label>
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
            localStorage.setItem("access_token", data.access);
            localStorage.setItem("refresh_token", data.refresh);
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
            if (!profile) {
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
                document.getElementById("output").textContent = data.error === 'account_locked' ? "Account is locked. Please contact support." : "Login failed. Please check your credentials.";
                btn.disabled = data.error === 'account_locked';
            }
        }
    } catch (error) {
        document.getElementById("output").textContent = error;
    }
});
function togglePw() {
    const p = document.getElementById('password');
    p.type = p.type === 'password' ? 'text' : 'password';
}
```


### CSP events (onclick, internal css, and inline css not works because of CSP security).
- create static\csp-events.js

```javascript
(() => {
  const parseArguments = (source) => {
    const args = [];
    let token = '';
    let quote = null;
    for (let i = 0; i < source.length; i += 1) {
      const character = source[i];
      if (quote) {
        if (character === quote && source[i - 1] !== '\\') quote = null;
        else token += character;
      } else if (character === '"' || character === "'") {
        quote = character;
      } else if (character === ',') {
        args.push(token.trim()); token = '';
      } else token += character;
    }
    if (token.trim() || source.trim()) args.push(token.trim());
    return args.map((value) => {
      if (value === 'true') return true;
      if (value === 'false') return false;
      if (value === 'null') return null;
      if (/^-?\d+(\.\d+)?$/.test(value)) return Number(value);
      return value;
    });
  };
  const dispatch = (expression, element) => {
    expression.split(';').map((part) => part.trim()).filter(Boolean).forEach((call) => {
      const match = /^([A-Za-z_$][\w$]*)\s*\((.*)\)$/.exec(call);
      if (!match || typeof window[match[1]] !== 'function') return;
      window[match[1]](...parseArguments(match[2]), element);
    });
  };
  document.addEventListener('click', (event) => {
    const element = event.target.closest('[data-csp-navigate], [data-csp-click]');
    if (!element) return;
    if (element.dataset.cspNavigate) window.location.assign(element.dataset.cspNavigate);
    else dispatch(element.dataset.cspClick, element);
  });
  document.addEventListener('keydown', (event) => {
    const element = event.target.closest('[data-csp-keydown]');
    if (!element) return;
    if ((event.key === 'Enter' || event.key === ' ') && element.dataset.cspClick) {
      event.preventDefault();
      dispatch(element.dataset.cspClick, element);
    }
  });
  document.addEventListener('change', (event) => {
    const element = event.target.closest('[data-csp-change]');
    if (!element) return;
    if (element.dataset.cspChange.includes('toggleTheme') && typeof window.toggleTheme === 'function') {
      const current = document.documentElement.getAttribute('data-theme') || 'light';
      if (element.value !== current) window.toggleTheme();
    }
  });
})();
```

## Registration Page

The registration page submits account information to the API and reports validation or registration results to the user.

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
                        password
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
        if (data.details) {
            let messages = [];
            Object.values(data.details)
                .forEach(errors => {
                    messages.push(
                        ...errors
                    );
                });
            output.textContent =messages.join(" ");
        }
        else {
            output.textContent =data.detail ||data.error ||"Registration failed.";
        }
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

### Authentication done!
### Forgot password will used the build-in default package's UI
### If you want to override: 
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

Package activation only sets Django `is_active`. It does not set a consumer
field such as `is_email_verified` or enforce organization invitation policy.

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

## Profile Page (Authenticated)

The authenticated profile flow centralizes access-token handling, refresh behavior, logout, profile updates, and password changes.

### Create centralized API Request & Refresh

### static\api-refresh-logout.js
```javascript
function getAccessToken() {return localStorage.getItem("access_token");}
function getRefreshToken() {return localStorage.getItem("refresh_token");}
function forceLogout() {localStorage.clear();window.location.href = "/login/";}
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
        localStorage.setItem("access_token",data.access);
        if (data.refresh) {
            localStorage.setItem("refresh_token",data.refresh);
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
    if (!response.ok) {throw new Error("Download failed.");}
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
    toast(response && response.ok ? "Profile updated." : "Profile could not be updated.", response && response.ok ? "success" : "error");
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

## customer/views.py

```python
from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
# security layer
from rest_framework.permissions import IsAuthenticated
from did_djcore.auth.permissions import role_permission

# Create your views here.
def customers_dashboard_view(request):
    # UI template
    return render(request, 'customers/customers.html')

# API
class CustomersDashboardAPIView(APIView):
    permission_classes = [
        # only authenticated user can access
        IsAuthenticated,
        # role customer can access this API
        role_permission("customer") # role_permission("admin", "teacher")
    ]
    
    def get(self, request, id=None):
        return Response({"result": 'Customers Dashboard'})
    
    def post(self, request):
        pass
    def put(self, request, id):
        pass
    def delete(self, request, id):
        pass
```

### Security
use this to secure APIs
```python
permission_classes = [
    # only authenticated user can access
    IsAuthenticated,
    # role customer can access this API
    role_permission("customer") # role_permission("admin", "teacher")
]
```

### Create urls.py

- customers\urls.py

```python
from django.urls import path
from .views import *
urlpatterns = [
    # ----------------------------------------------------
    # Pages
    # ----------------------------------------------------
    path('customer/', customers_dashboard_view, name='customer'),
    # ----------------------------------------------------
    # APIs
    # ----------------------------------------------------
    path("api/customer/",CustomersDashboardAPIView.as_view(),name="api-customer",),
    path("api/customer/<int:course_id>/",CustomersDashboardAPIView.as_view(),name="api-customer-detail",),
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
<a href="/profile">Profile</a>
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
        console.log("Unable to load courses.","error");
        return;
    }
    const result = await response.json();
    console.log(result);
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
from rest_framework.throttling import UserRateThrottle

class ExportThrottle(UserRateThrottle):
    scope = "report_export" # rate is set on .env

class ExportAPIView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ExportThrottle]
    def post(self, request):
        return Response({"status": "queued"}, status=202)
```

in your settings:

```python
REST_FRAMEWORK = {
    "DEFAULT_THROTTLE_RATES": {
        "report_export": "5/hour",
    }
}
```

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
CORE_ENABLE_API=true
JWT_SIGNING_KEY=CHANGE-ME-SEPARATE-JWT-KEY
CSRF_TRUSTED_ORIGINS=https://example.com
CORE_ENABLE_CORS=true
CORS_ALLOWED_ORIGINS=https://app.example.com
CORE_TRUST_PROXY=true
CORE_TRUSTED_PROXY_CIDRS=10.0.0.0/8
# Opt in only after every covered subdomain is HTTPS-ready.
CORE_HSTS_INCLUDE_SUBDOMAINS=false
CORE_HSTS_PRELOAD=false
# Add only explicit approved external CSP sources. Wildcards and unsafe keywords fail validation.
CORE_CSP_CONNECT_SRC=https://api.example.com
CORE_CSP_IMG_SRC=https://images.example.com
# Structured JSON alternative:
# CORE_CSP_ADDITIONS={"font-src":["https://fonts.example.com"]}
EMAIL_HOST=smtp.example.net
EMAIL_USER=no-reply@example.com
EMAIL_PASSWORD=CHANGE-ME
DEFAULT_FROM_EMAIL=no-reply@example.com
```

if some js library not works 'cause of CSP:
```env
CORE_CSP_SCRIPT_SRC=https://docs.opencv.org 'wasm-unsafe-eval'
```

---

# Permission

- Permissions complement authentication and role checks. Use the appropriate Django or DRF permission mechanism for the resource and request type.

- DRF does not automatically map Django model permissions. That mapping is application-level: create a DRF permission calling `request.user.has_perm("users.review_profilenote")`. The package exception handler emits stable `validation_error`, `authentication_failed`, `permission_denied`, and `rate_limited` errors.

### DJANGO-LEVEL SECURITY Assign model permission:
`user.user_permissions.add(Permission.objects.get(codename="review_profilenote"))`. Protect with `@permission_required("users.review_profilenote", raise_exception=True)`; template UI can use `{% if perms.users.review_profilenote %}`.

### Examples (this implementations are tested on Session-based Project):

#### Function-based Views (FBV)

Assign model permission: `user.user_permissions.add(Permission.objects.get(codename="review_profilenote"))`

Example:
```python
# users/models.py
class ProfileNote(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.CharField(max_length=200)
    class Meta:
        permissions = [("review_profilenote", "Can review profile notes")]
```

Protect with: `@permission_required("users.review_profilenote", raise_exception=True)`

Example:
```python
# users/views.py
from django.contrib.auth.decorators import permission_required

@permission_required("users.review_profilenote", raise_exception=True)
def review_notes(request):
    return render(request, "users/review_notes.html")
```

Template UI can use: `{% if perms.users.review_profilenote %}`


Checking Data Owner:
```python
@login_required
def note_detail(request, pk):
    note = get_object_or_404(ProfileNote, pk=pk)
    if note.owner_id != request.user.id and not request.user.is_superuser and request.user.role != "moderator":
        return HttpResponseForbidden("Not permitted for this object.")
    return render(request, "users/note_detail.html", {"note": note})
```

#### Class-based Views (CBV):

Permission Required Mixin:

```python
# students/views.py
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import DetailView

class ReviewView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    permission_required = "students.review_student"
    raise_exception = True
    template_name = "students/student_list.html"

    def get(self, request, *args, **kwargs): 
        return self.render_to_response({"students": Student.objects.all()})

class StudentDetailView(LoginRequiredMixin, DetailView):
    model = Student; 
    template_name = "students/student_detail.html"

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not can_view_student(request.user, self.object): 
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
```
