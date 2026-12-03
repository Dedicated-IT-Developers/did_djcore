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
    errors = []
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
