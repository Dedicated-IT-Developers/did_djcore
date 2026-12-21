from django.conf import settings
from django.core.checks import Error, Warning, Tags, register
from pathlib import Path
import os
import stat
from django.core.exceptions import ImproperlyConfigured

from .auth.config import registration_role_choices, registration_roles_enabled


def _core():
    return getattr(settings, "CORE_CONFIG", {}).get("CORE", {})


@register(Tags.security)
def core_security_checks(app_configs, **kwargs):
    core = _core()
    prod = core.get("ENV") == "prod"
    from .config.validation import configuration_checks

    errors = configuration_checks({name: getattr(settings, name) for name in dir(settings) if name.isupper()})
    validators = getattr(settings, "AUTH_PASSWORD_VALIDATORS", [])
    names = {item.get("NAME", "") for item in validators}
    minimum = next((item for item in validators if item.get("NAME", "").endswith("MinimumLengthValidator")), {})
    if prod and (not validators or core.get("PASSWORD_MIN_LENGTH", 0) < 12 or
            not {"django.contrib.auth.password_validation.CommonPasswordValidator", "django.contrib.auth.password_validation.NumericPasswordValidator"} <= names or
            minimum.get("OPTIONS", {}).get("min_length") != core.get("PASSWORD_MIN_LENGTH")):
        errors.append(Error("Configure the package password validators with a minimum length of at least 12.", id="core.E001"))
    if ((getattr(settings, "REST_FRAMEWORK", {}).get("NUM_PROXIES", 0) or core.get("TRUST_PROXY"))
            and not (core.get("TRUST_PROXY") and core.get("TRUSTED_PROXY_CIDRS"))):
        errors.append(Error("Forwarded client identity requires validated trusted proxy CIDRs.", id="core.E003"))
    cache = getattr(settings, "CACHES", {}).get("default", {})
    if prod and (not core.get("ENABLE_RATE_LIMITING") or not core.get("REDIS_REQUIRED") or "django_redis" not in cache.get("BACKEND", "") or cache.get("OPTIONS", {}).get("IGNORE_EXCEPTIONS")):
        errors.append(Error("Production authentication limits require fail-closed shared Redis.", id="core.E004"))
    if prod and getattr(settings, "SECURE_HSTS_SECONDS", 0) <= 0:
        errors.append(Error("Production requires HSTS.", id="core.E005"))
    if getattr(settings, "SECURE_HSTS_PRELOAD", False) and (not getattr(settings, "SECURE_HSTS_INCLUDE_SUBDOMAINS", False) or getattr(settings, "SECURE_HSTS_SECONDS", 0) < 31536000):
        errors.append(Error("HSTS preload requires includeSubDomains and one-year HSTS.", id="core.E006"))
    if prod and (getattr(settings, "DEBUG", True) or not getattr(settings, "ALLOWED_HOSTS", []) or "*" in getattr(settings, "ALLOWED_HOSTS", []) or not getattr(settings, "SECURE_SSL_REDIRECT", False) or not getattr(settings, "SESSION_COOKIE_SECURE", False) or not getattr(settings, "CSRF_COOKIE_SECURE", False)):
        errors.append(Error("Production TLS, cookie, and host settings are unsafe.", id="core.E007"))
    if prod and not str(core.get("PUBLIC_ORIGIN", "")).startswith("https://"):
        errors.append(Error("Production public origin must use HTTPS.", id="core.E008"))
    if registration_roles_enabled():
        try:
            registration_role_choices()
        except ImproperlyConfigured as exc:
            errors.append(Error(str(exc), id="core.E009"))
    smtp_backend = "django.core.mail.backends.smtp.EmailBackend"
    if getattr(settings, "EMAIL_BACKEND", "") == smtp_backend and not getattr(settings, "EMAIL_HOST", ""):
        errors.append(Error("SMTP email requires a non-empty EMAIL_HOST.", id="core.E010"))
    if getattr(settings, "EMAIL_USE_TLS", False) and getattr(settings, "EMAIL_USE_SSL", False):
        errors.append(Error("EMAIL_USE_TLS and EMAIL_USE_SSL cannot both be true.", id="core.E011"))
    if getattr(settings, "CORE_PRIVATE_MEDIA_CHECKS", True):
        root = Path(settings.CORE_PRIVATE_MEDIA_ROOT).expanduser().resolve()
        public = Path(settings.MEDIA_ROOT).expanduser().resolve()
        static = Path(settings.STATIC_ROOT).expanduser().resolve()
        if root == public or public in root.parents or root in public.parents or root == static or static in root.parents or root in static.parents:
            errors.append(Error("Private media root overlaps a public media or static directory.", id="core.E012"))
        if prod and root.exists() and os.name == "posix" and stat.S_IMODE(root.stat().st_mode) & 0o077:
            errors.append(Warning("Private media directory is accessible to group or others; review permissions and ACLs.", id="core.W001"))
        if prod:
            errors.append(Warning("Verify that the web server, CDN and backups cannot publicly serve private media; verify filesystem ACLs.", id="core.W002"))
    return errors

@register(Tags.security)
def auth_extension_checks(app_configs, **kwargs):
    from django.contrib.auth import get_user_model
    from .auth.extensions import login_mode, registration_form, password_hook_callbacks
    try:
        registration_form()
        password_hook_callbacks("CORE_PASSWORD_TRANSACTION_HOOKS")
        password_hook_callbacks("CORE_PASSWORD_COMMIT_HOOKS")
        if getattr(settings, 'CORE_AUTH_LOGIN_MODE', 'email') == 'email_or_username' and list(settings.AUTHENTICATION_BACKENDS) != ['did_djcore.auth.backends.EmailBackend']:
            return [Error('Identifier mode requires the package EmailBackend alone.', id='core.E025')]
        if login_mode() == 'email_or_username':
            fields = {field.name for field in get_user_model()._meta.concrete_fields}
            if 'username' not in fields:
                return [Error('email_or_username requires a concrete username field on AUTH_USER_MODEL.', id='core.E024')]
            if list(settings.AUTHENTICATION_BACKENDS) != ['did_djcore.auth.backends.EmailBackend']:
                return [Error('Identifier mode requires the package EmailBackend alone; fallback backends can bypass collision rejection.', id='core.E025')]
    except Exception:
        return [Error('Invalid authentication extension configuration; check registration, password hooks and login mode settings.', id='core.E026')]
    return []


@register(Tags.security)
def lifecycle_checks(app_configs, **kwargs):
    if not getattr(settings, "CORE_ACCOUNT_LIFECYCLE_ENABLED", False):
        return []
    from django.contrib.auth import get_user_model
    from django.db import models
    errors = []
    middleware = list(settings.MIDDLEWARE)
    lifecycle = "did_djcore.auth.lifecycle.PasswordLifecycleMiddleware"
    session = "django.contrib.auth.middleware.AuthenticationMiddleware"
    if lifecycle not in middleware or session not in middleware or middleware.index(lifecycle) < middleware.index(session):
        errors.append(Error("Lifecycle middleware must follow AuthenticationMiddleware.", id="core.E030"))
    name = getattr(settings, "CORE_PASSWORD_CHANGE_FIELD", "")
    if name:
        try:
            field = get_user_model()._meta.get_field(name)
            if name in {"is_active", "is_staff", "is_superuser"} or not isinstance(field, models.BooleanField) or field.null:
                raise ValueError
        except Exception:
            errors.append(Error("CORE_PASSWORD_CHANGE_FIELD requires a dedicated non-null Boolean user field.", id="core.E031"))
        hooks = getattr(settings, "CORE_PASSWORD_TRANSACTION_HOOKS", ())
        from .auth.lifecycle import clear_password_restriction
        if not any(hook in (clear_password_restriction, "did_djcore.auth.lifecycle.clear_password_restriction") for hook in hooks):
            errors.append(Error("Register clear_password_restriction as a transactional password hook.", id="core.E032"))
    jwt = getattr(settings, "SIMPLE_JWT", {})
    if getattr(settings, "REST_FRAMEWORK", {}):
        allowed = {"did_djcore.auth.lifecycle_authentication.LifecycleJWTAuthentication",
                   "did_djcore.auth.lifecycle_authentication.LifecycleSessionAuthentication",
                   "did_djcore.auth.api_keys.APIKeyAuthentication"}
        configured = settings.REST_FRAMEWORK.get("DEFAULT_AUTHENTICATION_CLASSES", ())
        if not configured or any(item not in allowed for item in configured):
            errors.append(Error("Lifecycle requires lifecycle-aware DRF authentication classes; audit per-view overrides too.", id="core.E033"))
        if (not jwt.get("CHECK_REVOKE_TOKEN") or jwt.get("CHECK_USER_IS_ACTIVE", True) is not True or
                jwt.get("TOKEN_REFRESH_SERIALIZER") != "did_djcore.auth.api.RevocationAwareTokenRefreshSerializer"):
            errors.append(Error("Lifecycle JWT requires active-user/password checks and the package refresh serializer.", id="core.E034"))
    if list(settings.AUTHENTICATION_BACKENDS) != ["did_djcore.auth.backends.EmailBackend"]:
        errors.append(Error("Lifecycle supports the package EmailBackend alone.", id="core.E035"))
    return errors


@register(Tags.security)
def observability_checks(app_configs, **kwargs):
    errors = []
    middleware = list(getattr(settings, "MIDDLEWARE", []))
    if getattr(settings, "CORE_REQUEST_ID_ENABLED", False) and (
        not middleware or middleware[0] != "did_djcore.observability.RequestIDMiddleware"
    ):
        errors.append(Error("Request-ID middleware must be first to inspect the original socket peer.", id="core.E036"))
    handler = getattr(settings, "LOGGING", {}).get("handlers", {}).get("rotating_file", {})
    if handler.get("filename"):
        try:
            destination = Path(handler["filename"]).resolve()
            if any(destination.is_relative_to(Path(root).resolve()) for root in (
                getattr(settings, "MEDIA_ROOT", ""), getattr(settings, "STATIC_ROOT", "")
            ) if root):
                errors.append(Error("Rotating logs must be outside public media/static roots.", id="core.E037"))
        except (ValueError, OSError, TypeError):
            errors.append(Error("Rotating log filename must be a valid private path.", id="core.E037"))
    return errors
