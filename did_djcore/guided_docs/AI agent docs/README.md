# Package Name: did-djcore

Description: Reusable Django core settings for quickly configuring projects with common defaults and optional integrations. Secure, modular Django project foundation with environment-aware settings.

> **Purpose**
>
> This README is the **general setup guide** for `did-djcore`. It covers the common Django project foundation, custom user model, environment configuration, package settings, URL integration, and general security/error handling.

> **Configuration authority:** Read [../CONFIGURATION.md](../CONFIGURATION.md)
> before changing settings. This manual provides workflow guidance; its
> examples must match the authoritative reference.
>
> Authentication implementation is intentionally separated into two guides:
>
> - `README-SESSION.md` — session-based authentication
> - `README-API.md` — API/JWT-based authentication
>
> Follow this README first, then continue with the authentication guide that matches your project architecture.

## Package scope

The package provides reusable Django configuration and security-related building blocks, including the following:

- Rate Limits
- Redis
- CSRF
- CSP
- Session
- Cookies/HTTPS
- Audit
- Authentication
- more...

## Installation:

Use the following sequence to create a clean Django project and connect the package before implementing authentication-specific behavior.

### Create the project environment

Set up an isolated Python environment so the project's dependencies remain separate from the system Python installation.

Open a terminal and create a project folder:

```py -m venv env```

### Activate

```env\Scripts\activate```

### Upgrade pip

```python -m pip install --upgrade pip```

### Install the package

```pip install did-djcore[full]```


### Create the Django project

Create the Django project using `config` as the project configuration package.

```django-admin startproject config .```

### Create the users application

The `users` application will contain the project's custom user model and user-specific behavior.

```py manage.py startapp users```

### Create the custom user model

The following model establishes email-based authentication and the role structure used by the package examples.

users/models.py

```python
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        if not extra_fields.get('is_staff'):
            raise ValueError("Superuser must have is_staff=True")
        if not extra_fields.get('is_superuser'):
            raise ValueError("Superuser must have is_superuser=True")
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    """Custom user that uses email instead of username."""
    ROLE_CHOICES = (
        ("admin", "Admin"),
        ("manager", "Manager"), # created by admin
        ("officer", "Officer"), # created by manager
        ("cashier", "Cashier"), # created by manager
        ("customer", "Customer"),
    )
    username = None
    email = models.EmailField(
        _("email address"),
        unique=True,
        db_index=True,
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="customer",
        db_index=True,
    )
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)  # Consumer policy; package activation sets only is_active
    date_joined = models.DateTimeField(default=timezone.now)
    activation_token_created = models.DateTimeField(
        _('activation token created'),
        null=True,
        blank=True
    )
    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ['first_name', 'last_name']

    def __str__(self):
        return self.email
    
    class Meta:
        indexes = [
            models.Index(fields=["last_name", "first_name"]),
        ]
```

### Create Superuser

```py manage.py createsuperuser```

### Register the users application

users/apps.py

```python
from django.apps import AppConfig
class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "users"
```

### Activate users app at settings.py and AUTH_USER_MODEL

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'users', # users app
]

AUTH_USER_MODEL='users.CustomUser'
```

### Create Migrations and Migrate

```
py manage.py makemigrations users
py manage.py migrate
```

### Create the environment file

Keep environment-specific values outside the Python source code. Use the API or SESSION example that matches the authentication architecture you will implement next.

### sample dev .env for API-based project:

```env
DJANGO_ENV=dev

SECRET_KEY=replace-this-with-a-long-development-secret-key
ALLOWED_HOSTS=127.0.0.1,localhost
CORE_PUBLIC_ORIGIN=http://127.0.0.1:8000

AUTH_USER_MODEL=users.CustomUser
AUTH_ROLE_FIELD=role
AUTH_DEFAULT_ROLE=customer
AUTH_DENY_BEHAVIOR=forbidden

CORE_ENABLE_API=true
JWT_SIGNING_KEY=your-256-bit-secret-key

CORE_ENABLE_RATE_LIMITING=true

JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=1

API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min
API_AUTHENTICATED_RATE=1000/min

CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true
REDIS_URL=redis://127.0.0.1:6379/1

CORE_ENABLE_CORS=false
CORE_TRUST_PROXY=false

# CORE_CSP_SCRIPT_SRC=https://docs.opencv.org 'wasm-unsafe-eval'
# CORE_CSP_STYLE_SRC=https://cdn.example.com
# CORE_CSP_FONT_SRC=https://fonts.example.com
# CORE_CSP_IMG_SRC=blob:
```

### sample dev .env for SESSION-based:
```env
DJANGO_ENV=dev
SECRET_KEY=change-me-only-for-local-development
AUTH_USER_MODEL=users.CustomUser
AUTH_ROLE_FIELD=role
AUTH_DEFAULT_ROLE=customer
AUTH_ROLE_REDIRECTS=manager=/manager/,admin=/admin/,customer=/customer/,officer=/officer/,cashier=/cashier/
AUTH_DENY_BEHAVIOR=redirect
CORE_PUBLIC_ORIGIN=http://localhost:8000

AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
```

### Note: make sure that you have a running redis server (https://upstash.com/)

Redis is used by the configurations that enable Redis-backed functionality; make sure the configured Redis endpoint is reachable before running the application.

### Replace your entire `settings.py` with:

DID-DJCore loads the project-root `.env` during import, then builds the shared settings.

```python
from did_djcore import *  # Package loads the project-root .env

INSTALLED_APPS += [
    'users',
]

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = "config.asgi.application"

STATIC_URL = "static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]
```

### Migrate: 

Apply the database migrations after the package and custom user model have been registered.
`py manage.py migrate`

### include Authentication at `config\urls.py`

The common authentication URL configuration is included here. The detailed session/API routes are documented separately.

```python
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('did_djcore.auth.urls')),
]
```

### Run:

Start the development server to verify that the project configuration loads successfully.

`py manage.py runserver`

### Check: `http://127.0.0.1:8000/auth/login/`


Note: Those authentication is a `session-based`, 
if you want API-based, use `path('api/auth/', include('did_djcore.auth.api_urls')),`

### API

The API route can be enabled in addition to the common authentication routes. The complete API-based implementation is maintained in `README-API.md`.

```python
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('did_djcore.auth.urls')),
    path('api/auth/', include('did_djcore.auth.api_urls')),
]
```

Full implementation of API-based:
- README-API.md

For Session-based:
- README-SESSION.md


---
## Django and API error handling

Use application-level error pages for browser requests while allowing API endpoints to return structured JSON errors. The original package behavior and separation between browser and API responses are preserved below.

- APPLICATION-LEVEL 

Create `templates/400.html`, `403.html`,` 404.html`, `405.html`, `500.html` with a simple public message. With `DEBUG=False` Django renders 400/403/404/500 templates; `DEBUG=True` shows debugging output instead. 405 is normally generated by method decorators/views and may need an application response policy—do not expose internals.

config/urls.py

```python
from django.conf.urls import handler400, handler403, handler404, handler500
handler400 = "config.errors.bad_request"
handler403 = "config.errors.permission_denied"
handler404 = "config.errors.not_found"
handler500 = "config.errors.server_error"
```

config/errors.py

```python
from django.shortcuts import render
def bad_request(request, exception=None): return render(request, "400.html", status=400)
def permission_denied(request, exception=None): return render(request, "403.html", status=403)
def not_found(request, exception=None): return render(request, "404.html", status=404)
def server_error(request): return render(request, "500.html", status=500)
```

Package role denial is a redirect or 403 based on `AUTH_DENY_BEHAVIOR`; package API has its own JSON exception handler. DRF API exceptions do not use Django HTML handlers. `Browser request → HTML`; `API request → JSON {"error":"permission_denied"}`. Log exceptions server-side through Django/core.security; never return traceback, secrets, SQL, filesystem paths, or exception text.

---

### You can now proceed to:

Full implementation of API-based:
- `README-API.md`

For Session-based:
- `README-SESSION.md`

---

# For the Full production ready environment:

# API production .env

```environment
# ============================================================
# PRODUCTION — API/JWT AUTHENTICATION
# ============================================================


# ============================================================
# 1. ENVIRONMENT
# ============================================================

DJANGO_ENV=prod

SECRET_KEY=replace-with-a-strong-unique-django-secret-key

TIME_ZONE=Asia/Manila
LANGUAGE_CODE=en-us


# ============================================================
# 2. HOSTS AND PUBLIC ORIGIN
# ============================================================

# Hostnames only; do not include https://
ALLOWED_HOSTS=api.example.com

# Must use HTTPS in production.
# Do not include a trailing slash or path.
CORE_PUBLIC_ORIGIN=https://api.example.com

# Needed only for browser/session endpoints such as Django admin.
CSRF_TRUSTED_ORIGINS=https://api.example.com


# ============================================================
# 3. POSTGRESQL DATABASE
# ============================================================

DB_ENGINE=django.db.backends.postgresql
DB_NAME=replace-api-database
DB_USER=replace-api-database-user
DB_PASSWORD=replace-with-strong-database-password
DB_HOST=replace-database-host
DB_PORT=5432

DB_CONN_MAX_AGE=60


# ============================================================
# 4. CUSTOM USER AND SHARED AUTHENTICATION
# ============================================================

AUTH_USER_MODEL=users.CustomUser
AUTH_ROLE_FIELD=role
AUTH_DEFAULT_ROLE=customer

AUTH_VERIFY_HOURS=24
AUTH_RESET_SECONDS=3600
PASSWORD_MIN_LENGTH=12


# ============================================================
# 5. ENABLE API
# ============================================================

CORE_ENABLE_API=true

# General anonymous API requests
API_PUBLIC_RATE=100/min

# General authenticated requests per user
API_AUTHENTICATED_RATE=1000/min

# Sensitive API endpoints
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min


# ============================================================
# 6. JWT
# ============================================================

JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=1
JWT_ALGORITHM=HS256

# Use a different secret from SECRET_KEY.
JWT_SIGNING_KEY=replace-with-a-separate-strong-jwt-signing-key


# ============================================================
# 7. CURRENT PACKAGE MANUAL API LIMITS
# ============================================================

# The attached package currently performs additional manual
# rate checks inside several API views.
#
# These are package auth-view budgets in addition to DRF API throttles.

AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h


# ============================================================
# 8. REDIS AND RATE LIMITING
# ============================================================

# Required by this package in production.
CORE_ENABLE_RATE_LIMITING=true
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true

# Use authentication and TLS according to your Redis provider.
#
# Standard example:
# redis://username:password@redis-host:6379/1
#
# TLS example:
# rediss://username:password@redis-host:6380/1
REDIS_URL=rediss://replace-user:replace-password@replace-redis-host:6380/1


# ============================================================
# 9. CORS
# ============================================================

# Set true only when a browser frontend is hosted on
# a different origin.
CORE_ENABLE_CORS=false

# Used only when CORE_ENABLE_CORS=true.
# Example:
# CORS_ALLOWED_ORIGINS=https://app.example.com
CORS_ALLOWED_ORIGINS=


# ============================================================
# 10. EMAIL
# ============================================================

# Required by the package in production.
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USE_TLS=true

EMAIL_USER=no-reply@example.com
EMAIL_PASSWORD=replace-with-email-password
DEFAULT_FROM_EMAIL=no-reply@example.com


# ============================================================
# 11. HTTPS AND HSTS
# ============================================================

SECURE_HSTS_SECONDS=31536000

# Enable only when every subdomain supports HTTPS.
CORE_HSTS_INCLUDE_SUBDOMAINS=false

# Keep false until the domain is ready for permanent preload.
CORE_HSTS_PRELOAD=false


# ============================================================
# 12. TRUSTED REVERSE PROXY
# ============================================================

# Safest default.
CORE_TRUST_PROXY=false
CORE_TRUSTED_PROXY_CIDRS=

# If TLS terminates at a controlled reverse proxy, configure:
#
# CORE_TRUST_PROXY=true
# CORE_TRUSTED_PROXY_CIDRS=replace-with-exact-proxy-ip/32


# ============================================================
# 13. FILE UPLOAD LIMITS
# ============================================================

# 10 MiB
MAX_UPLOAD_BYTES=10485760
MAX_MEMORY_UPLOAD_BYTES=10485760


# ============================================================
# 14. OPTIONAL CSP ADDITIONS
# ============================================================

CORE_CSP_ADDITIONS=

CORE_CSP_SCRIPT_SRC=
CORE_CSP_STYLE_SRC=
CORE_CSP_IMG_SRC=
CORE_CSP_FONT_SRC=
CORE_CSP_CONNECT_SRC=
CORE_CSP_MEDIA_SRC=
CORE_CSP_FRAME_SRC=
CORE_CSP_OBJECT_SRC=
CORE_CSP_MANIFEST_SRC=
CORE_CSP_WORKER_SRC=
```


# SESSION production .env

```environment
# ============================================================
# PRODUCTION — SESSION/FORM AUTHENTICATION
# ============================================================


# ============================================================
# 1. ENVIRONMENT
# ============================================================

DJANGO_ENV=prod

SECRET_KEY=replace-with-a-strong-unique-django-secret-key

TIME_ZONE=Asia/Manila
LANGUAGE_CODE=en-us


# ============================================================
# 2. HOSTS AND ORIGINS
# ============================================================

# Hostnames only; do not include https://
ALLOWED_HOSTS=www.example.com,example.com

# Must use HTTPS in production.
# Do not include a trailing slash or path.
CORE_PUBLIC_ORIGIN=https://www.example.com

# Required for trusted browser form submissions.
CSRF_TRUSTED_ORIGINS=https://www.example.com,https://example.com


# ============================================================
# 3. POSTGRESQL DATABASE
# ============================================================

DB_ENGINE=django.db.backends.postgresql
DB_NAME=replace-session-database
DB_USER=replace-session-database-user
DB_PASSWORD=replace-with-strong-database-password
DB_HOST=replace-database-host
DB_PORT=5432

DB_CONN_MAX_AGE=60


# ============================================================
# 4. CUSTOM USER AND ROLES
# ============================================================

AUTH_USER_MODEL=users.CustomUser
AUTH_ROLE_FIELD=role
AUTH_DEFAULT_ROLE=customer

AUTH_ROLE_REDIRECTS=manager=/manager/,admin=/admin/,customer=/customer/,officer=/officer/,cashier=/cashier/

# Redirect denied session users to their role destination.
AUTH_DENY_BEHAVIOR=redirect


# ============================================================
# 5. SESSION AUTHENTICATION URLS
# ============================================================

LOGIN_URL=/auth/login/

# Used when a user's role has no configured destination.
LOGIN_REDIRECT_URL=/dashboard/

LOGOUT_REDIRECT_URL=/auth/login/

ADMIN_URL=admin/


# ============================================================
# 6. ACCOUNT SECURITY
# ============================================================

AUTH_VERIFY_HOURS=24
AUTH_RESET_SECONDS=3600

# Production security check requires at least 12.
PASSWORD_MIN_LENGTH=12


# ============================================================
# 7. SESSION RATE LIMITS
# ============================================================

CORE_ENABLE_RATE_LIMITING=true

AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m


# ============================================================
# 8. DISABLE API AND CORS
# ============================================================

CORE_ENABLE_API=false
CORE_ENABLE_CORS=false

CORS_ALLOWED_ORIGINS=


# ============================================================
# 9. REDIS
# ============================================================

# Required by the package in production.
CORE_ENABLE_REDIS=true
CORE_REDIS_REQUIRED=true

# Use the exact URL supplied by your Redis provider.
REDIS_URL=rediss://replace-user:replace-password@replace-redis-host:6380/1


# ============================================================
# 10. EMAIL
# ============================================================

# Required in production.
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USE_TLS=true

EMAIL_USER=no-reply@example.com
EMAIL_PASSWORD=replace-with-email-password
DEFAULT_FROM_EMAIL=no-reply@example.com


# ============================================================
# 11. HTTPS AND HSTS
# ============================================================

SECURE_HSTS_SECONDS=31536000

# Enable only when every subdomain supports HTTPS.
CORE_HSTS_INCLUDE_SUBDOMAINS=false

# Keep false until the domain is ready for permanent preload.
CORE_HSTS_PRELOAD=false


# ============================================================
# 12. TRUSTED REVERSE PROXY
# ============================================================

# Keep disabled unless the application is behind a controlled
# reverse proxy or load balancer.
CORE_TRUST_PROXY=false
CORE_TRUSTED_PROXY_CIDRS=

# Controlled reverse-proxy example:
#
# CORE_TRUST_PROXY=true
# CORE_TRUSTED_PROXY_CIDRS=replace-with-exact-proxy-ip/32


# ============================================================
# 13. FILE UPLOAD LIMITS
# ============================================================

# 10 MiB
MAX_UPLOAD_BYTES=10485760
MAX_MEMORY_UPLOAD_BYTES=10485760


# ============================================================
# 14. CONTENT SECURITY POLICY
# ============================================================

# Leave empty when all resources are self-hosted.
CORE_CSP_ADDITIONS=

# Add only trusted external origins.
#
# Examples:
# CORE_CSP_SCRIPT_SRC=https://cdn.example.com
# CORE_CSP_IMG_SRC=https://images.example.com
# CORE_CSP_CONNECT_SRC=https://api.example.com

CORE_CSP_SCRIPT_SRC=
CORE_CSP_STYLE_SRC=
CORE_CSP_IMG_SRC=
CORE_CSP_FONT_SRC=
CORE_CSP_CONNECT_SRC=
CORE_CSP_MEDIA_SRC=
CORE_CSP_FRAME_SRC=
CORE_CSP_OBJECT_SRC=
CORE_CSP_MANIFEST_SRC=
CORE_CSP_WORKER_SRC=

```


# FULL production .env

```environment
# ============================================================
# DJANGO PROJECT CORE SETTINGS
# Complete development configuration
#
# [SHARED]     Session and API
# [SESSION]    Session/form authentication only
# [API]        REST API/JWT only
# [DEPLOYMENT] Whole Django project
# ============================================================


# ============================================================
# 1. ENVIRONMENT
# ============================================================

# [DEPLOYMENT]
# Accepted: dev, test, prod
# Aliases: local, development, testing, production
DJANGO_ENV=dev

# [DEPLOYMENT]
# Optional absolute project root.
# Leave unset to use the package's detected project directory.
# DJANGO_BASE_DIR=C:/devs/myproject

# [DEPLOYMENT]
# Replace this because the previous key was exposed.
SECRET_KEY=replace-with-a-new-random-django-secret-key

# [DEPLOYMENT]
TIME_ZONE=Asia/Manila
LANGUAGE_CODE=en-us


# ============================================================
# 2. HOSTS AND ORIGINS
# ============================================================

# [DEPLOYMENT]
# Comma-separated hostnames without URL schemes.
ALLOWED_HOSTS=localhost,127.0.0.1

# [SHARED]
# Absolute origin without a trailing slash or URL path.
CORE_PUBLIC_ORIGIN=http://localhost:8000

# [SESSION / BROWSER]
# Comma-separated absolute origins.
CSRF_TRUSTED_ORIGINS=http://localhost:8000


# ============================================================
# 3. DATABASE
# ============================================================

# [DEPLOYMENT]
# SQLite development configuration
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3

# Not required for SQLite.
DB_USER=
DB_PASSWORD=
DB_HOST=
DB_PORT=

# Default: 0 in development, 60 in production
DB_CONN_MAX_AGE=0


# ============================================================
# 4. CUSTOM USER AND ROLE CONFIGURATION
# ============================================================

# [SHARED]
AUTH_USER_MODEL=users.CustomUser

# [SHARED]
# CustomUser field containing the user's role.
AUTH_ROLE_FIELD=role

# [SHARED]
# Role assigned to newly registered users.
AUTH_DEFAULT_ROLE=customer

# [SESSION]
# Role-based redirects after session login or denied access.
AUTH_ROLE_REDIRECTS=manager=/manager/,admin=/admin/,customer=/customer/,officer=/officer/,cashier=/cashier/

# [SESSION]
# Accepted behavior:
# redirect  = send the user to their role destination
# forbidden = return HTTP 403
#
# This does not affect API permissions.
AUTH_DENY_BEHAVIOR=redirect


# ============================================================
# 5. SESSION LOGIN AND LOGOUT URLS
# ============================================================

# [SESSION]
LOGIN_URL=/auth/login/

# [SESSION]
# Used when the user's role has no AUTH_ROLE_REDIRECTS entry.
LOGIN_REDIRECT_URL=/dashboard/

# [SESSION]
LOGOUT_REDIRECT_URL=/auth/login/

# [SESSION]
# Package normalizes this to include one trailing slash.
ADMIN_URL=admin/


# ============================================================
# 6. ACCOUNT SECURITY
# ============================================================

# [SHARED]
# Account activation token validity in hours.
AUTH_VERIFY_HOURS=24

# [SHARED]
# Password reset token validity in seconds.
AUTH_RESET_SECONDS=3600

# [SHARED]
# Production should remain at least 12.
PASSWORD_MIN_LENGTH=12


# ============================================================
# 7. SESSION/FORM RATE LIMITING
# ============================================================

# [SHARED INFRASTRUCTURE]
CORE_ENABLE_RATE_LIMITING=true

# [SESSION]
# Valid units:
# s = second
# m = minute
# h = hour
# d = day

AUTH_LOGIN_RATE=10/m
AUTH_REGISTER_RATE=5/m
AUTH_ACTIVATION_RESEND_RATE=3/h
AUTH_PASSWORD_RESET_RATE=5/m
AUTH_PASSWORD_CHANGE_RATE=5/m


# ============================================================
# 8. REST API
# ============================================================

# [API]
# Enables Django REST Framework and Simple JWT.
CORE_ENABLE_API=true

# [API]
# General anonymous API request limit.
API_PUBLIC_RATE=100/min

# [API]
# General authenticated API request limit per user.
API_AUTHENTICATED_RATE=1000/min

# [API]
# Endpoint-specific limits.
API_LOGIN_RATE=10/min
API_REGISTER_RATE=5/min
API_RESET_RATE=5/min


# ============================================================
# 9. JWT
# ============================================================

# [API]
# Access-token validity in minutes.
JWT_ACCESS_MINUTES=15

# [API]
# Refresh-token validity in days.
JWT_REFRESH_DAYS=1

# [API]
JWT_ALGORITHM=HS256

# [API]
# If empty, SECRET_KEY is used.
# A separate strong secret is recommended for production.
JWT_SIGNING_KEY=


# ============================================================
# 10. CORS
# ============================================================

# [API]
# Enable when a separate frontend, such as React, calls the API.
CORE_ENABLE_CORS=false

# [API]
# Used only when CORE_ENABLE_CORS=true.
# Comma-separated absolute origins.
CORS_ALLOWED_ORIGINS=http://localhost:3000


# ============================================================
# 11. REDIS AND SHARED RATE-LIMIT CACHE
# ============================================================

# [SHARED INFRASTRUCTURE]
# Development may use the local-memory cache.
CORE_ENABLE_REDIS=false

# [SHARED INFRASTRUCTURE]
REDIS_URL=redis://127.0.0.1:6379/1

# [SHARED INFRASTRUCTURE]
# Set true in production.
# When true, Redis failures cause protected requests to fail closed.
CORE_REDIS_REQUIRED=false


# ============================================================
# 12. EMAIL
# ============================================================

# [SHARED]
# In dev/test, the package uses Django's console email backend.
# These SMTP settings are required primarily in production.

EMAIL_HOST=
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_USER=
EMAIL_PASSWORD=

# Supported legacy fallback:
# EMAIL_PASS=

DEFAULT_FROM_EMAIL=webmaster@localhost


# ============================================================
# 13. TRUSTED REVERSE PROXY
# ============================================================

# [DEPLOYMENT]
# Keep false for direct local development.
CORE_TRUST_PROXY=false

# [DEPLOYMENT]
# Configure only addresses/CIDRs belonging to controlled proxies.
# Example:
# CORE_TRUSTED_PROXY_CIDRS=127.0.0.1/32,10.0.0.0/8
CORE_TRUSTED_PROXY_CIDRS=


# ============================================================
# 14. HTTPS AND HSTS
# ============================================================

# [DEPLOYMENT]
# Development default: 0
# Production recommendation: 31536000
SECURE_HSTS_SECONDS=0

# [DEPLOYMENT]
CORE_HSTS_INCLUDE_SUBDOMAINS=false

# [DEPLOYMENT]
# Enabling preload requires:
# SECURE_HSTS_SECONDS=31536000
# CORE_HSTS_INCLUDE_SUBDOMAINS=true
CORE_HSTS_PRELOAD=false


# ============================================================
# 15. FILE UPLOAD LIMITS
# ============================================================

# [SHARED]
# Maximum request-data size in bytes.
# 10485760 = 10 MiB
MAX_UPLOAD_BYTES=10485760

# [SHARED]
# Maximum uploaded-file in-memory size.
MAX_MEMORY_UPLOAD_BYTES=10485760


# ============================================================
# 16. CONTENT SECURITY POLICY
# ============================================================

# [SESSION / BROWSER SECURITY]
# Optional one-line JSON mapping.
#
# Example:
# CORE_CSP_ADDITIONS={"script-src":["https://cdn.example.com"],"img-src":["https://images.example.com"]}
#
# The package rejects:
# *
# 'unsafe-inline'
# 'unsafe-eval'
CORE_CSP_ADDITIONS=

# Individual comma-separated additions.
# Leave empty unless external resources are required.

CORE_CSP_SCRIPT_SRC=
CORE_CSP_STYLE_SRC=
CORE_CSP_IMG_SRC=
CORE_CSP_FONT_SRC=
CORE_CSP_CONNECT_SRC=
CORE_CSP_MEDIA_SRC=
CORE_CSP_FRAME_SRC=
CORE_CSP_OBJECT_SRC=
CORE_CSP_MANIFEST_SRC=
CORE_CSP_WORKER_SRC=
```
