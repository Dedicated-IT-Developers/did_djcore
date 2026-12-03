from __future__ import annotations

from copy import deepcopy


DEFAULTS = {
    "CORE": {
        "BASE_DIR": None,
        "TIME_ZONE": "UTC",
        "LANGUAGE_CODE": "en-us",
        "SITE_ID": 1,
        "ENABLE_API": False,
        "ENABLE_CORS": False,
        "CORS_ALLOW_CREDENTIALS": False,
        "ENABLE_API_KEYS": False,
        "ENABLE_REDIS": False,
        "ENABLE_RATE_LIMITING": True,
        "RATE_LIMIT_FAIL_CLOSED": True,
        "AUTH_USER_MODEL": "users.CustomUser",
        "LOGIN_URL": "/auth/login/",
        "LOGIN_REDIRECT_URL": "/dashboard/",
        "LOGOUT_REDIRECT_URL": "/auth/login/",
        "MAX_UPLOAD_BYTES": 10 * 1024 * 1024,
        "MAX_MEMORY_UPLOAD_BYTES": 10 * 1024 * 1024,
        "ADMIN_URL": "admin/",
        "AUTH_DEFAULT_ROLE": "user",
        "AUTH_ROLE_FIELD": "role",
        "ALLOW_ROLE_ON_REGISTRATION": False,
        "ROLES_ON_REGISTRATION": [],
        "AUTH_ROLE_REDIRECTS": {},
        "AUTH_DENY_BEHAVIOR": "redirect",
        "AUTH_VERIFY_HOURS": 24,
        "AUTH_RESET_SECONDS": 3600,
        "PUBLIC_ORIGIN": "http://localhost",
        "AUTH_LOGIN_RATE": "10/m",
        "AUTH_REGISTER_RATE": "5/m",
        "AUTH_PASSWORD_RESET_RATE": "5/m",
        "AUTH_PASSWORD_CHANGE_RATE": "5/m",
        "AUTH_ACTIVATION_RESEND_RATE": "3/h",
        "API_PUBLIC_RATE": "100/min",
        "API_AUTHENTICATED_RATE": "1000/min",
        "API_LOGIN_RATE": "10/min",
        "API_REGISTER_RATE": "5/min",
        "API_RESET_RATE": "5/min",
        "PASSWORD_MIN_LENGTH": 12,
        "JWT_ACCESS_MINUTES": 15,
        "JWT_REFRESH_DAYS": 1,
        "JWT_ALGORITHM": "HS256",
        "REDIS_URL": "redis://127.0.0.1:6379/1",
        "REDIS_REQUIRED": False,
        "EMAIL_HOST": "",
        "EMAIL_PORT": 587,
        "EMAIL_USER": "",
        "EMAIL_PASSWORD": "",
        "EMAIL_USE_TLS": True,
        "EMAIL_USE_SSL": False,
        "EMAIL_TIMEOUT": 10,
        "DEFAULT_FROM_EMAIL": "",
        "CORS_ALLOWED_ORIGINS": [],
        "CSRF_TRUSTED_ORIGINS": [],
        "ALLOWED_HOSTS": [],
        "TRUST_PROXY": False,
    }
}


def copy_defaults() -> dict:
    return deepcopy(DEFAULTS)
