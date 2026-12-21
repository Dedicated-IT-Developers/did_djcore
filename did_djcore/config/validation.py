"""Validation of effective settings, including consumer overrides.

No service connections, environment reads, or optional dependency imports occur here.
"""
from django.core.checks import Error, Warning
from django.core.exceptions import ImproperlyConfigured

from .origins import normalize_origin


def configuration_checks(values):
    """Return Django diagnostics for a settings mapping; never include secret values."""
    core = values.get("CORE_CONFIG", {}).get("CORE", {})
    prod = core.get("ENV") == "prod"
    messages = rate_configuration_checks(values)
    if prod:
        secret = values.get("SECRET_KEY", "")
        if not isinstance(secret, str) or not secret.strip():
            messages.append(Error("SECRET_KEY must be non-empty in production; supply it through a secret manager.", id="core.E013"))
        elif len(secret) < 50 or len(set(secret)) < 5 or secret.startswith("django-insecure-"):
            messages.append(Warning("SECRET_KEY does not meet recommended strength. Plan rotation using SECRET_KEY_FALLBACKS; never print the key.", id="core.W003"))
        if values.get("DEBUG", False) or not all(values.get(key, False) for key in (
            "SECURE_SSL_REDIRECT", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE"
        )):
            messages.append(Error("Production requires DEBUG=False, HTTPS redirect and secure session/CSRF cookies.", id="core.E014"))
        hosts = values.get("ALLOWED_HOSTS", [])
        if not hosts or "*" in hosts or (core.get("REQUIRE_EXACT_HOSTS", True) and any(
            host.startswith(".") or "*" in host for host in hosts
        )):
            messages.append(Error("Production requires explicit ALLOWED_HOSTS; use CORE_REQUIRE_EXACT_HOSTS=false only for reviewed subdomain boundaries.", id="core.E015"))
        if not core.get("RATE_LIMIT_FAIL_CLOSED", True):
            messages.append(Error("Production requires CORE_CONFIG.CORE.RATE_LIMIT_FAIL_CLOSED=True.", id="core.E016"))
        cache = values.get("CACHES", {}).get("default", {})
        if not core.get("ENABLE_RATE_LIMITING") or not core.get("REDIS_REQUIRED") or "django_redis" not in cache.get("BACKEND", "") or cache.get("OPTIONS", {}).get("IGNORE_EXCEPTIONS"):
            messages.append(Error("Production requires enabled rate limits and required shared Redis with IGNORE_EXCEPTIONS=False.", id="core.E020"))
        if values.get("SECURE_HSTS_SECONDS", 0) <= 0:
            messages.append(Error("Production requires positive SECURE_HSTS_SECONDS.", id="core.E021"))
        database = values.get("DATABASES", {}).get("default", {})
        if not database.get("NAME") or database.get("ENGINE", "").endswith("sqlite3"):
            messages.append(Error("Production requires a named persistent non-SQLite database.", id="core.E022"))
        if not values.get("SECURE_CSP"):
            messages.append(Warning("Production CSP enforcement is empty; report-only observes but does not block. Review this explicit override.", id="core.W004"))

    if values.get("SECURE_HSTS_PRELOAD") and (not values.get("SECURE_HSTS_INCLUDE_SUBDOMAINS") or values.get("SECURE_HSTS_SECONDS", 0) < 31536000):
        messages.append(Error("HSTS preload requires includeSubDomains and at least one year.", id="core.E023"))
    if values.get("SECURE_PROXY_SSL_HEADER"):
        messages.append(Warning("SECURE_PROXY_SSL_HEADER bypasses package peer validation; ensure the proxy strips untrusted forwarding headers.", id="core.W005"))
    for key in ("CSRF_TRUSTED_ORIGINS", "CORS_ALLOWED_ORIGINS"):
        for origin in values.get(key, []):
            try:
                normalize_origin(origin, require_https=prod, allow_subdomain_wildcard=key == "CSRF_TRUSTED_ORIGINS")
            except (ValueError, TypeError, AttributeError):
                messages.append(Error(f"{key} contains an invalid origin; use explicit scheme/host/port and HTTPS in production.", id="core.E017"))
                break
    # Read the effective middleware, because consumers can override installation.
    if "did_djcore.http.CORSMiddleware" in values.get("MIDDLEWARE", []) and not values.get("CORS_ALLOWED_ORIGINS"):
        messages.append(Error("CORSMiddleware requires explicit CORS_ALLOWED_ORIGINS.", id="core.E018"))
    mailer = values.get("MAILERS", {}).get("default", {})
    options = mailer.get("OPTIONS", {})
    if mailer.get("BACKEND") == "django.core.mail.backends.smtp.EmailBackend":
        if not options.get("host") or (options.get("use_tls") and options.get("use_ssl")):
            messages.append(Error("SMTP MAILERS.default requires host and mutually exclusive use_tls/use_ssl options.", id="core.E019"))
    return messages


def validate_settings(values):
    """Raise on invalid effective settings; return warnings without changing values.

Call after all consumer assignments. This supplements, not replaces, Django's
system checks and deployment checks.
"""
    messages = configuration_checks(values)
    errors = [message for message in messages if isinstance(message, Error)]
    if errors:
        raise ImproperlyConfigured("; ".join(f"{message.id}: {message.msg}" for message in errors))
    return messages


def rate_configuration_checks(values):
    """Validate package-owned rates/modes, including effective Python overrides."""
    from ..auth.rate_limit import parse_rate, parse_api_rate
    core = values.get("CORE_CONFIG", {}).get("CORE", {})
    errors = []
    for name, default, choices in (
        ("RATE_LIMIT_WINDOW_MODE", "fixed", ("fixed", "first_attempt")),
        ("API_RATE_LIMIT_WINDOW_MODE", "sliding", ("sliding", "first_attempt")),
    ):
        if core.get(name, default) not in choices:
            errors.append(Error(f"CORE_CONFIG.CORE.{name} must be {' or '.join(choices)}.", id="core.E027"))
    if any(core.get(name) == "first_attempt" for name in ("RATE_LIMIT_WINDOW_MODE", "API_RATE_LIMIT_WINDOW_MODE")):
        cache = values.get("CACHES", {}).get("default", {})
        options = cache.get("OPTIONS", {})
        if (cache.get("BACKEND") != "django_redis.cache.RedisCache"
                or options.get("IGNORE_EXCEPTIONS", False)
                or options.get("CLIENT_CLASS", "django_redis.client.DefaultClient") != "django_redis.client.DefaultClient"):
            errors.append(Error("First-attempt windows require default django_redis.cache.RedisCache, DefaultClient and IGNORE_EXCEPTIONS=False; enable CORE_ENABLE_REDIS and CORE_REDIS_REQUIRED.", id="core.E028"))
    for name in (
        "AUTH_LOGIN_RATE", "AUTH_LOGIN_IDENTIFIER_RATE", "AUTH_REGISTER_RATE",
        "AUTH_REGISTER_IDENTIFIER_RATE", "AUTH_PASSWORD_RESET_RATE",
        "AUTH_PASSWORD_CHANGE_RATE", "AUTH_ACTIVATION_RESEND_RATE", "AUTH_INVITATION_NETWORK_RATE",
    ):
        if name in core:
            rate = core[name]
            try:
                parse_rate(rate)
            except ValueError:
                errors.append(Error(f"CORE_CONFIG.CORE.{name} requires a count from 1 to 2147483647 and 1s..365d duration (for example 5/10m).", id="core.E029"))
    rates = values.get("REST_FRAMEWORK", {}).get("DEFAULT_THROTTLE_RATES", {})
    for scope in ("api_public", "api_authenticated", "api_login", "api_register", "api_reset"):
        if scope not in rates or rates[scope] is None:
            continue
        try:
            parse_api_rate(rates[scope])
        except ValueError:
            errors.append(Error(f"REST_FRAMEWORK.DEFAULT_THROTTLE_RATES.{scope} requires a positive bounded rate (for example 10/min or 5/10m).", id="core.E029"))
    return errors
