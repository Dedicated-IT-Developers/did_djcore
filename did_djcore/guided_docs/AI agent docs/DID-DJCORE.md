# AI Agent Reference — did-djcore

## Package identity

Package:

```text
did-djcore
```

Description:

> Reusable Django core settings for quickly configuring projects with common defaults and optional integrations. Secure, modular Django project foundation with environment-aware settings.

## Package scope

The current documentation covers:

- Rate Limits
- Redis
- CSRF
- CSP
- Session
- Cookies/HTTPS
- Audit
- Authentication
- Roles
- Permissions
- API/JWT authentication

## General Django setup

The documented project foundation uses:

```text
config/
users/
manage.py
.env
```

Install:

```bash
pip install did-djcore[full]
```

Create project:

```bash
django-admin startproject config .
```

Create users app:

```bash
py manage.py startapp users
```

## Custom user model

The documented `CustomUser`:

- extends `AbstractUser`;
- removes `username`;
- uses `email` as `USERNAME_FIELD`;
- makes email unique and indexed;
- contains a `role` field;
- defaults new users to `customer`;
- starts `is_active=False`; DID-DJCore activation sets only `is_active`, while
  custom email-verification fields and invitation policy remain project-owned;
- stores activation-token creation time;
- uses a custom `UserManager`.

Documented roles:

```text
admin
manager
officer
cashier
customer
```

Important role-management comments in the source documentation:

- manager — created by admin
- officer — created by manager
- cashier — created by manager

Configure:

```python
AUTH_USER_MODEL = "users.CustomUser"
```

## Settings loading

The package loads `.env` before building its settings, so the consumer settings file can stay short:

```python
from did_djcore import *  # Package loads the project-root .env
```

Then add project applications:

```python
INSTALLED_APPS += [
    "users",
]
```

## URL integration

Common authentication:

```python
path("auth/", include("did_djcore.auth.urls")),
```

API authentication:

```python
path(
    "api/auth/",
    include("did_djcore.auth.api_urls"),
),
```

Application URLs should remain in the application's own `urls.py`.

## Environment configuration

The package documentation separates environment concerns into:

- shared Django configuration;
- session/form authentication configuration;
- API/JWT configuration;
- Redis/rate-limiting configuration;
- database configuration;
- email configuration;
- HTTPS/HSTS configuration;
- reverse-proxy configuration;
- CSP configuration;
- upload limits.

### Important variables

Common/shared examples include:

```text
DJANGO_ENV
SECRET_KEY
TIME_ZONE
LANGUAGE_CODE
ALLOWED_HOSTS
CORE_PUBLIC_ORIGIN
AUTH_USER_MODEL
AUTH_ROLE_FIELD
AUTH_DEFAULT_ROLE
AUTH_VERIFY_HOURS
AUTH_RESET_SECONDS
PASSWORD_MIN_LENGTH
CORE_ENABLE_RATE_LIMITING
CORE_ENABLE_REDIS
CORE_REDIS_REQUIRED
REDIS_URL
EMAIL_HOST
EMAIL_PORT
EMAIL_USE_TLS
EMAIL_USER
EMAIL_PASSWORD
DEFAULT_FROM_EMAIL
```

API-specific examples:

```text
CORE_ENABLE_API
JWT_ACCESS_MINUTES
JWT_REFRESH_DAYS
JWT_ALGORITHM
JWT_SIGNING_KEY
API_PUBLIC_RATE
API_AUTHENTICATED_RATE
API_LOGIN_RATE
API_REGISTER_RATE
API_RESET_RATE
CORE_ENABLE_CORS
CORS_ALLOWED_ORIGINS
```

Session-specific examples:

```text
AUTH_ROLE_REDIRECTS
AUTH_DENY_BEHAVIOR
LOGIN_URL
LOGIN_REDIRECT_URL
LOGOUT_REDIRECT_URL
ADMIN_URL
AUTH_LOGIN_RATE
AUTH_REGISTER_RATE
AUTH_ACTIVATION_RESEND_RATE
AUTH_PASSWORD_RESET_RATE
AUTH_PASSWORD_CHANGE_RATE
```

## Production rules

Production configuration in the source documentation uses:

- PostgreSQL;
- Redis;
- HTTPS;
- HSTS configuration;
- controlled reverse proxy configuration where applicable;
- production SMTP;
- environment/secret-manager values;
- explicit CORS origins where required;
- explicit CSP sources.

Do not copy example credentials into a real deployment.

## Error handling

Browser requests and API requests have different response expectations.

Browser-facing errors use Django HTML handlers/templates.

API errors use the package/API exception handling and should return structured JSON rather than Django debug HTML.

Never expose:

- traceback;
- secrets;
- SQL;
- filesystem paths;
- internal exception text.

## Migrations

After registering the custom user model:

```bash
py manage.py makemigrations users
py manage.py migrate
```

For an already-configured project, do not recreate migrations unnecessarily. Inspect migration state first.

## Agent rule

When a requested feature touches authentication, settings, URLs, roles, permissions, rate limiting, CSP, Redis, or production configuration, read this document plus the relevant API or SESSION document before editing.
