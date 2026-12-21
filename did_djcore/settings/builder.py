from __future__ import annotations

import os
import shlex
import secrets
import json
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
import ipaddress

from django.utils.csp import CSP

from ..config.defaults import copy_defaults
from ..config.env import env, env_bool, env_int, env_list
from ..config.loader import deep_merge
from ..config.runtime import ENV, IS_DEV, IS_PROD, IS_TEST
from ..config.origins import normalize_origin


def _base_dir() -> Path:
    configured = os.getenv("DJANGO_BASE_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return Path.cwd().resolve()


def _staticfiles_backend() -> str:
    # Manifest lookup requires collectstatic, which a new development/test
    # project has not run. Production keeps fingerprinted WhiteNoise assets.
    if IS_PROD:
        return "whitenoise.storage.CompressedManifestStaticFilesStorage"
    return "django.contrib.staticfiles.storage.StaticFilesStorage"


def _secret_key() -> str:
    value = os.getenv("SECRET_KEY")
    if value and (not IS_PROD or value.strip()):
        return value
    if IS_PROD:
        raise RuntimeError(
            "SECRET_KEY is required when DJANGO_ENV=prod. "
            "Use a secret manager or environment variable."
        )
    return secrets.token_urlsafe(64)


def _database(base_dir: Path) -> dict:
    database_url = env("DATABASE_URL")
    try:
        parsed = urlsplit(database_url) if database_url else None
        if parsed:
            parsed.port  # Validate without including credentials in errors.
    except ValueError:
        raise ValueError("DATABASE_URL has an invalid host or port; use a valid database URL.") from None
    query = parse_qs(parsed.query, keep_blank_values=True) if parsed else {}
    if parsed and parsed.scheme in {"sqlite", "sqlite3"}:
        url_engine, url_name = "django.db.backends.sqlite3", unquote(parsed.path or "").lstrip("/") or ":memory:"
        url_user = url_password = url_host = url_port = ""
    elif parsed and parsed.scheme in {"postgres", "postgresql"}:
        url_engine, url_name = "django.db.backends.postgresql", unquote(parsed.path.lstrip("/"))
        url_user, url_password, url_host, url_port = unquote(parsed.username or ""), unquote(parsed.password or ""), parsed.hostname or "", str(parsed.port or "")
    elif parsed and parsed.scheme in {"mysql", "mysql2", "mysql+pymysql", "mysql+mysqlclient"}:
        url_engine, url_name = "django.db.backends.mysql", unquote(parsed.path.lstrip("/"))
        url_user, url_password, url_host, url_port = unquote(parsed.username or ""), unquote(parsed.password or ""), parsed.hostname or "", str(parsed.port or "")
    elif parsed:
        raise ValueError("DATABASE_URL must use sqlite, postgres/postgresql, or mysql.")
    else:
        url_engine = url_name = url_user = url_password = url_host = url_port = ""

    # DATABASE_URL supplies the base connection; explicit DB_* values win over
    # individual URL components for deployment-specific adjustments.
    configured_engine = env("DB_ENGINE", url_engine or None)
    engine = configured_engine or "django.db.backends.sqlite3"
    name = env("DB_NAME", url_name or ("db.sqlite3" if not IS_PROD else ""))
    if IS_PROD and (not configured_engine and not database_url or engine.endswith("sqlite3") or not name):
        raise RuntimeError(
            "Production requires DATABASE_URL or a non-SQLite DB_ENGINE and persistent DB_NAME."
        )
    if engine.endswith("sqlite3") and name != ":memory:" and not name.startswith("/"):
        name = str(base_dir / name)
    result = {
        "default": {
            "ENGINE": engine,
            "NAME": name,
            "USER": env("DB_USER", url_user),
            "PASSWORD": env("DB_PASSWORD", url_password),
            "HOST": env("DB_HOST", url_host),
            "PORT": env("DB_PORT", url_port),
            "CONN_MAX_AGE": env_int("DB_CONN_MAX_AGE", 60 if IS_PROD else 0),
        }
    }
    options = {}
    sslmode = env("DB_SSLMODE", (query.get("sslmode") or [None])[0])
    if sslmode and engine.endswith("postgresql"):
        options["sslmode"] = sslmode
    connect_timeout = env("DB_CONNECT_TIMEOUT", (query.get("connect_timeout") or [None])[0])
    if connect_timeout:
        try:
            options["connect_timeout"] = int(connect_timeout)
        except ValueError:
            raise ValueError("DB_CONNECT_TIMEOUT must be an integer.") from None
    if engine.endswith("mysql"):
        charset = env("DB_CHARSET", (query.get("charset") or [None])[0])
        if charset:
            options["charset"] = charset
        ssl = {key: value for key, value in {
            "ca": env("DB_SSL_CA"), "cert": env("DB_SSL_CERT"), "key": env("DB_SSL_KEY")
        }.items() if value}
        if ssl:
            options["ssl"] = ssl
    if options:
        result["default"]["OPTIONS"] = options
    return result


def _cache(*, rate_limiting_enabled: bool) -> dict:
    redis_enabled = env_bool("CORE_ENABLE_REDIS", False)
    redis_required = env_bool("CORE_REDIS_REQUIRED", IS_PROD)
    if IS_PROD and (not rate_limiting_enabled or not redis_enabled or not redis_required):
        raise RuntimeError(
            "Production authentication protection requires CORE_ENABLE_RATE_LIMITING=true, "
            "CORE_ENABLE_REDIS=true, and CORE_REDIS_REQUIRED=true."
        )
    redis_url = env("REDIS_URL", "redis://127.0.0.1:6379/1")

    if redis_enabled:
        return {
            "default": {
                "BACKEND": "django_redis.cache.RedisCache",
                "LOCATION": redis_url,
                "OPTIONS": {
                    "CLIENT_CLASS": "django_redis.client.DefaultClient",
                    "IGNORE_EXCEPTIONS": not redis_required,
                    "CONNECTION_POOL_KWARGS": {
                        "health_check_interval": env_int("REDIS_HEALTH_CHECK_INTERVAL", 30),
                        "socket_connect_timeout": env_int("REDIS_SOCKET_CONNECT_TIMEOUT", 5),
                        "socket_timeout": env_int("REDIS_SOCKET_TIMEOUT", 5),
                    },
                },
                "TIMEOUT": 300,
                "KEY_PREFIX": env("REDIS_KEY_PREFIX", "did-djcore"),
            }
        }

    # LocMem is deterministic and requires no service for dev/test.
    return {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": f"django-project-core-{ENV}",
            "TIMEOUT": 300,
        }
    }


def _email() -> dict:
    smtp_backend = "django.core.mail.backends.smtp.EmailBackend"
    default_backend = (
        "django.core.mail.backends.console.EmailBackend"
        if IS_DEV or IS_TEST
        else smtp_backend
    )
    backend = env("EMAIL_BACKEND", default_backend)
    host = env("EMAIL_HOST", "")
    user = env("EMAIL_USER", "")
    password = env("EMAIL_PASSWORD", env("EMAIL_PASS", ""))
    default_from = env("DEFAULT_FROM_EMAIL", user or "webmaster@localhost")
    use_tls = env_bool("EMAIL_USE_TLS", True)
    use_ssl = env_bool("EMAIL_USE_SSL", False)
    timeout = env_int("EMAIL_TIMEOUT", 10)

    if use_tls and use_ssl:
        raise ValueError("EMAIL_USE_TLS and EMAIL_USE_SSL cannot both be true.")
    if backend == smtp_backend and not host:
        raise RuntimeError("EMAIL_HOST is required when EMAIL_BACKEND selects SMTP.")
    if not 1 <= timeout <= 120:
        raise ValueError("EMAIL_TIMEOUT must be between 1 and 120 seconds.")

    # Django 6.1 introduced MAILERS and deprecated the EMAIL_* settings.
    # Keep the environment variable names stable, but emit only the new
    # settings surface so consumers don't inherit deprecation warnings.
    options = {}
    if backend == smtp_backend:
        options = {
            "host": host,
            "port": env_int("EMAIL_PORT", 587),
            "use_tls": use_tls,
            "use_ssl": use_ssl,
            "timeout": timeout,
            "username": user,
            "password": password,
        }

    return {
        "MAILERS": {
            "default": {
                "BACKEND": backend,
                "OPTIONS": options,
            }
        },
        "DEFAULT_FROM_EMAIL": default_from,
    }


_CSP_EXTENSION_DIRECTIVES = {
    "script-src", "style-src", "img-src", "font-src", "connect-src",
    "media-src", "frame-src", "object-src", "manifest-src", "worker-src",
}


def _validate_csp_source(source: str) -> str:
    """Permit explicit CSP source expressions, never wildcard convenience input."""
    if not isinstance(source, str):
        raise ValueError("CSP sources must be strings.")
    source = source.strip()
    if not source or "*" in source or source in {"'unsafe-inline'", "'unsafe-eval'"}:
        raise ValueError("CSP additions must be explicit safe source expressions, not wildcards or unsafe keywords.")
    if source in {"'self'", "'none'", "data:", "blob:"}:
        return source
    try:
        parsed = urlsplit(source)
        if parsed.scheme not in {"http", "https", "ws", "wss"} or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
            raise ValueError
        normalized = normalize_origin(source if parsed.scheme in {"http", "https"} else f"{'https' if parsed.scheme == 'wss' else 'http'}://{source.split('://', 1)[1]}")
    except ValueError:
        raise ValueError("Invalid CSP source expression; use an explicit safe origin.") from None
    if parsed.scheme in {"ws", "wss"}:
        normalized = f"{parsed.scheme}://{normalized.split('://', 1)[1]}"
    if not normalized:
        raise ValueError("Invalid CSP source expression; use an explicit safe origin.")
    return normalized


_CSP_SCHEME_DIRECTIVES = {
    "data:": {"img-src", "font-src", "media-src"},
    "blob:": {"img-src", "font-src", "media-src"},
}


def _validate_csp_addition(directive: str, source: str) -> str:
    if not isinstance(source, str):
        raise ValueError("CSP sources must be strings.")
    # WebAssembly can be enabled without allowing JavaScript eval().
    if source.strip() == "'wasm-unsafe-eval'":
        if directive != "script-src":
            raise ValueError("'wasm-unsafe-eval' is only permitted for CSP script-src.")
        return source.strip()
    value = _validate_csp_source(source)
    if IS_PROD and value.startswith(("http://", "ws://")):
        raise ValueError("Production CSP origins must use HTTPS or WSS.")
    for scheme, allowed_directives in _CSP_SCHEME_DIRECTIVES.items():
        if value == scheme and directive not in allowed_directives:
            raise ValueError(f"{scheme} is not permitted for CSP {directive}.")
    return value


def _trusted_proxy_cidrs() -> list[str]:
    enabled = env_bool("CORE_TRUST_PROXY", False)
    values = env_list("CORE_TRUSTED_PROXY_CIDRS")
    if enabled and not values:
        raise ValueError("CORE_TRUST_PROXY requires CORE_TRUSTED_PROXY_CIDRS.")
    result = []
    for value in values:
        try:
            network = ipaddress.ip_network(value, strict=False)
        except ValueError:
            raise ValueError("Invalid trusted proxy CIDR; use an explicit IP network.") from None
        if network.prefixlen == 0:
            raise ValueError("Trusted proxy CIDRs must not trust the entire IPv4 or IPv6 range.")
        result.append(str(network))
    return result


def _cookie_samesite(name: str, default: str = "Lax") -> str:
    value = env(name, default)
    normalized = str(value).strip().lower()
    accepted = {"strict": "Strict", "lax": "Lax", "none": "None"}
    if normalized not in accepted:
        raise ValueError(f"{name} must be Strict, Lax, or None.")
    return accepted[normalized]


def _safe_header_value(name: str, default: str) -> str:
    value = str(env(name, default))
    if not value or any(char in value for char in "\r\n"):
        raise ValueError(f"{name} must be a non-empty single-line header value.")
    return value


def _private_cache_control(name: str = "CORE_PRIVATE_RESPONSE_CACHE_CONTROL") -> str:
    value = _safe_header_value(name, "private, no-store")
    normalized = value.lower()
    directives = {part.strip().split("=", 1)[0].strip() for part in normalized.split(",")}
    if {"public", "s-maxage"} & directives or not {
        "private", "no-store", "no-cache"
    } & directives:
        raise ValueError(
            f"{name} must include private, no-store, or no-cache and must not include public or s-maxage."
        )
    return value


def _csp_env_sources(encoded: str) -> list[str]:
    """Parse comma- or whitespace-separated CSP sources from an environment value."""
    try:
        values = shlex.split(str(encoded).replace(",", " "))
    except ValueError:
        raise ValueError("CSP source environment values contain invalid quoting.") from None
    keyword_names = {"self", "none", "wasm-unsafe-eval"}
    return [f"'{value}'" if value in keyword_names else value for value in values]


def _csp_additions(overrides: dict | None = None) -> dict[str, list[str]]:
    raw: dict = {}
    encoded = env("CORE_CSP_ADDITIONS", "")
    if encoded:
        try:
            raw.update(json.loads(encoded))
        except (TypeError, ValueError):
            raise ValueError("CORE_CSP_ADDITIONS must be a JSON directive-to-sources mapping.") from None
    for directive in _CSP_EXTENSION_DIRECTIVES:
        name = f"CORE_CSP_{directive.upper().replace('-', '_')}"
        encoded_values = env(name, "")
        values = _csp_env_sources(encoded_values)
        if values:
            raw[directive] = [*raw.get(directive, []), *values]
    if overrides and overrides.get("CORE_CSP_ADDITIONS"):
        raw.update(overrides["CORE_CSP_ADDITIONS"])
    result = {}
    for directive, sources in raw.items():
        if directive not in _CSP_EXTENSION_DIRECTIVES or not isinstance(sources, (list, tuple)):
            raise ValueError("CSP additions require a supported directive and a list of sources.")
        result[directive] = [_validate_csp_addition(directive, source) for source in sources]
    return result


def _csp(additions: dict | None = None) -> dict:
    # Nonce support allows secure inline scripts/styles without unsafe-inline.
    policy = {
        "default-src": [CSP.SELF],
        "base-uri": [CSP.SELF],
        "object-src": [CSP.NONE],
        "frame-ancestors": [CSP.NONE],
        "form-action": [CSP.SELF],
        "img-src": [CSP.SELF, "data:"],
        "font-src": [CSP.SELF],
        "connect-src": [CSP.SELF],
        "script-src": [CSP.SELF, CSP.NONCE],
        "style-src": [CSP.SELF, CSP.NONCE],
    }
    for directive, sources in (additions or {}).items():
        policy.setdefault(directive, []).extend(source for source in sources if source not in policy.get(directive, []))
    return {
        "SECURE_CSP": policy,
        "SECURE_CSP_REPORT_ONLY": {},
    }


def _public_origin() -> str:
    value = env("CORE_PUBLIC_ORIGIN", "http://localhost").rstrip("/")
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        raise ValueError(
            "CORE_PUBLIC_ORIGIN must be an absolute origin without a path, query, or fragment."
        )
    if IS_PROD and not env("CORE_PUBLIC_ORIGIN"):
        raise RuntimeError("CORE_PUBLIC_ORIGIN is required when DJANGO_ENV=prod.")
    if IS_PROD and parsed.scheme != "https":
        raise ValueError("CORE_PUBLIC_ORIGIN must use https:// in production.")
    return value


def _logging(base_dir: Path) -> dict:
    result = {
        "LOGGING": {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "[{asctime}] {levelname} {name}: {message}",
                    "style": "{",
                },
                "security": {
                    "()": "did_djcore.auth.audit.JSONAuditFormatter",
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                },
                "security_console": {
                    "class": "logging.StreamHandler",
                    "formatter": "security",
                },
            },
            "loggers": {
                "django": {"handlers": ["console"], "level": "WARNING", "propagate": False},
                "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
                "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},
                "core.app": {"handlers": ["console"], "level": "INFO", "propagate": False},
                "core.security": {"handlers": ["security_console"], "level": "INFO", "propagate": False},
            },
        }
    }
    from ..observability import configure_logging
    result["LOGGING"] = configure_logging(result["LOGGING"], base_dir)
    return result


def build_settings(overrides: dict | None = None) -> dict:
    base_dir = _base_dir()
    static_dir = base_dir / "staticfiles"
    media_dir = base_dir / "media"

    configured_hosts = env_list(
        "ALLOWED_HOSTS",
        ["localhost", "127.0.0.1", "::1"] if not IS_PROD else [],
    )
    trusted_origins = env_list("CSRF_TRUSTED_ORIGINS")
    cors_origins = env_list("CORS_ALLOWED_ORIGINS")
    public_origin = _public_origin()
    trusted_origins = [normalize_origin(value, require_https=IS_PROD, allow_subdomain_wildcard=True) for value in trusted_origins]
    cors_origins = [normalize_origin(value, require_https=IS_PROD) for value in cors_origins]

    api_enabled = env_bool("CORE_ENABLE_API", False)
    cors_enabled = env_bool("CORE_ENABLE_CORS", False)
    cors_allow_credentials = env_bool("CORE_CORS_ALLOW_CREDENTIALS", False)
    api_keys_enabled = env_bool("CORE_ENABLE_API_KEYS", False)
    rate_limiting_enabled = env_bool("CORE_ENABLE_RATE_LIMITING", True)

    if api_keys_enabled and not api_enabled:
        raise RuntimeError("CORE_ENABLE_API_KEYS requires CORE_ENABLE_API=true.")
    if cors_enabled and not cors_origins:
        raise RuntimeError("CORE_ENABLE_CORS requires at least one CORS_ALLOWED_ORIGINS entry.")
    trusted_proxy_cidrs = _trusted_proxy_cidrs()

    if IS_PROD and not configured_hosts:
        raise RuntimeError("ALLOWED_HOSTS must be explicitly configured when DJANGO_ENV=prod.")
    if IS_PROD and "*" in configured_hosts:
        raise RuntimeError("ALLOWED_HOSTS must not contain '*' when DJANGO_ENV=prod.")
    if IS_PROD and env_bool("CORE_REQUIRE_EXACT_HOSTS", True) and any(
        host.startswith(".") or "*" in host for host in configured_hosts
    ):
        raise RuntimeError("Production ALLOWED_HOSTS must contain exact hostnames when CORE_REQUIRE_EXACT_HOSTS=true.")

    apps = [
        "did_djcore",
        "django.contrib.admin",
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "django.contrib.sessions",
        "django.contrib.messages",
        "django.contrib.staticfiles",
    ]

    middleware = [
        "django.middleware.security.SecurityMiddleware",
        "django.middleware.csp.ContentSecurityPolicyMiddleware",
        "whitenoise.middleware.WhiteNoiseMiddleware",
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.middleware.common.CommonMiddleware",
        "django.middleware.csrf.CsrfViewMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
        "django.contrib.messages.middleware.MessageMiddleware",
        "django.middleware.clickjacking.XFrameOptionsMiddleware",
    ]

    if env_bool("CORE_TRUST_PROXY", False) and trusted_proxy_cidrs:
        middleware.insert(0, "did_djcore.http.TrustedProxyClientIPMiddleware")

    if cors_enabled:
        middleware.insert(0, "did_djcore.http.CORSMiddleware")

    if api_enabled:
        apps.extend(["rest_framework", "rest_framework_simplejwt.token_blacklist"])

    hsts_include_subdomains = env_bool("CORE_HSTS_INCLUDE_SUBDOMAINS", False)
    hsts_preload = env_bool("CORE_HSTS_PRELOAD", False)
    hsts_seconds = env_int("SECURE_HSTS_SECONDS", 31536000 if IS_PROD else 0)
    if hsts_preload and (not hsts_include_subdomains or hsts_seconds < 31536000):
        raise ValueError("CORE_HSTS_PRELOAD requires CORE_HSTS_INCLUDE_SUBDOMAINS=true and one-year HSTS.")
    security = {
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SECURE": IS_PROD,
        "SESSION_COOKIE_SAMESITE": _cookie_samesite("SESSION_COOKIE_SAMESITE"),
        "SESSION_COOKIE_AGE": env_int("SESSION_COOKIE_AGE", 1209600),
        "SESSION_EXPIRE_AT_BROWSER_CLOSE": env_bool("SESSION_EXPIRE_AT_BROWSER_CLOSE", False),
        "SESSION_SAVE_EVERY_REQUEST": env_bool("SESSION_SAVE_EVERY_REQUEST", False),
        "CSRF_COOKIE_HTTPONLY": False,
        "CSRF_COOKIE_SECURE": IS_PROD,
        "CSRF_COOKIE_SAMESITE": _cookie_samesite("CSRF_COOKIE_SAMESITE"),
        "CSRF_COOKIE_AGE": env_int("CSRF_COOKIE_AGE", 31449600),
        "CSRF_USE_SESSIONS": False,
        "X_FRAME_OPTIONS": "DENY",
        "SECURE_CONTENT_TYPE_NOSNIFF": True,
        "SECURE_REFERRER_POLICY": "strict-origin-when-cross-origin",
        "SECURE_CROSS_ORIGIN_OPENER_POLICY": "same-origin",
        "SECURE_SSL_REDIRECT": IS_PROD,
        "SECURE_HSTS_SECONDS": hsts_seconds,
        "SECURE_HSTS_INCLUDE_SUBDOMAINS": hsts_include_subdomains,
        "SECURE_HSTS_PRELOAD": hsts_preload,
        # Django must never consume a raw client-supplied forwarding header.
        # TrustedProxyClientIPMiddleware normalizes a validated peer's scheme.
        "SECURE_PROXY_SSL_HEADER": None,
    }

    core_config = copy_defaults()["CORE"]
    core_config.update({
        "BASE_DIR": str(base_dir),
        "ENV": ENV,
        "ENABLE_API": api_enabled,
        "ENABLE_CORS": cors_enabled,
        "CORS_ALLOW_CREDENTIALS": cors_allow_credentials,
        "ENABLE_API_KEYS": api_keys_enabled,
        "AUTH_USER_MODEL": env("AUTH_USER_MODEL", "users.CustomUser"),
        "AUTH_DEFAULT_ROLE": env("AUTH_DEFAULT_ROLE", "user"),
        "AUTH_ROLE_FIELD": env("AUTH_ROLE_FIELD", "role"),
        "ALLOW_ROLE_ON_REGISTRATION": env_bool("ALLOW_ROLE_ON_REGISTRATION", False),
        "ROLES_ON_REGISTRATION": env_list("ROLES_ON_REGISTRATION"),
        "ADMIN_URL": env("ADMIN_URL", "admin/").strip("/") + "/",
        "AUTH_ROLE_REDIRECTS": _role_redirects(),
        "AUTH_DENY_BEHAVIOR": env("AUTH_DENY_BEHAVIOR", "redirect"),
        "AUTH_VERIFY_HOURS": env_int("AUTH_VERIFY_HOURS", 24),
        "AUTH_PUBLIC_REGISTRATION_ENABLED": env_bool("AUTH_PUBLIC_REGISTRATION_ENABLED", True),
        "AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED": env_bool("AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED", True),
        "AUTH_RESET_SECONDS": env_int("AUTH_RESET_SECONDS", 3600),
        "PUBLIC_ORIGIN": public_origin,
        "RATE_LIMIT_WINDOW_MODE": env("CORE_RATE_LIMIT_WINDOW_MODE", "fixed"),
        "API_RATE_LIMIT_WINDOW_MODE": env("API_RATE_LIMIT_WINDOW_MODE", "sliding"),
        "AUTH_LOGIN_RATE": env("AUTH_LOGIN_RATE", "10/m"),
        "AUTH_LOGIN_IDENTIFIER_RATE": env("AUTH_LOGIN_IDENTIFIER_RATE", "20/m"),
        "AUTH_REGISTER_RATE": env("AUTH_REGISTER_RATE", "5/m"),
        "AUTH_REGISTER_IDENTIFIER_RATE": env("AUTH_REGISTER_IDENTIFIER_RATE", "5/h"),
        "AUTH_PASSWORD_RESET_RATE": env("AUTH_PASSWORD_RESET_RATE", "5/m"),
        "AUTH_PASSWORD_CHANGE_RATE": env("AUTH_PASSWORD_CHANGE_RATE", "5/m"),
        "AUTH_ACTIVATION_RESEND_RATE": env("AUTH_ACTIVATION_RESEND_RATE", "3/h"),
        "AUTH_INVITATION_NETWORK_RATE": env("AUTH_INVITATION_NETWORK_RATE", "100/m"),
        "API_PUBLIC_RATE": env("API_PUBLIC_RATE", "100/min"),
        "API_AUTHENTICATED_RATE": env("API_AUTHENTICATED_RATE", "1000/min"),
        "API_LOGIN_RATE": env("API_LOGIN_RATE", "10/min"),
        "API_REGISTER_RATE": env("API_REGISTER_RATE", "5/min"),
        "API_RESET_RATE": env("API_RESET_RATE", "5/min"),
        "PASSWORD_MIN_LENGTH": env_int("PASSWORD_MIN_LENGTH", 12),
        "JWT_ACCESS_MINUTES": env_int("JWT_ACCESS_MINUTES", 15),
        "JWT_REFRESH_DAYS": env_int("JWT_REFRESH_DAYS", 1),
        "JWT_ALGORITHM": env("JWT_ALGORITHM", "HS256"),
        "REDIS_URL": env("REDIS_URL", "redis://127.0.0.1:6379/1"),
        "REDIS_REQUIRED": env_bool("CORE_REDIS_REQUIRED", IS_PROD and env_bool("CORE_ENABLE_REDIS", False)),
        "REDIS_KEY_PREFIX": env("REDIS_KEY_PREFIX", "did-djcore"),
        "REDIS_SOCKET_CONNECT_TIMEOUT": env_int("REDIS_SOCKET_CONNECT_TIMEOUT", 5),
        "REDIS_SOCKET_TIMEOUT": env_int("REDIS_SOCKET_TIMEOUT", 5),
        "REDIS_HEALTH_CHECK_INTERVAL": env_int("REDIS_HEALTH_CHECK_INTERVAL", 30),
        "MAX_UPLOAD_FIELDS": env_int("MAX_UPLOAD_FIELDS", 1000),
        "MAX_UPLOAD_FILES": env_int("MAX_UPLOAD_FILES", 100),
        "PERMISSIONS_POLICY": _safe_header_value("CORE_PERMISSIONS_POLICY", "camera=(), microphone=(), geolocation=(), payment=(), usb=()"),
        "PRIVATE_RESPONSE_CACHE_CONTROL": _private_cache_control(),
        "SESSION_COOKIE_AGE": env_int("SESSION_COOKIE_AGE", 1209600),
        "CSRF_COOKIE_AGE": env_int("CSRF_COOKIE_AGE", 31449600),
        "ENABLE_RATE_LIMITING": rate_limiting_enabled,
        "TRUST_PROXY": env_bool("CORE_TRUST_PROXY", False),
        "TRUSTED_PROXY_CIDRS": trusted_proxy_cidrs,
        "REQUIRE_EXACT_HOSTS": env_bool("CORE_REQUIRE_EXACT_HOSTS", IS_PROD),
    })
    # Package limiters parse these at request time; reject invalid deployment
    # configuration during settings construction instead of failing open later.
    from ..auth.rate_limit import parse_rate
    for key in (
        "AUTH_LOGIN_RATE",
        "AUTH_LOGIN_IDENTIFIER_RATE",
        "AUTH_REGISTER_RATE",
        "AUTH_REGISTER_IDENTIFIER_RATE",
        "AUTH_PASSWORD_RESET_RATE",
        "AUTH_PASSWORD_CHANGE_RATE",
        "AUTH_ACTIVATION_RESEND_RATE",
        "AUTH_INVITATION_NETWORK_RATE",
    ):
        try:
            parse_rate(core_config[key])
        except ValueError:
            raise ValueError(f"{key} must use a count from 1 to 2147483647 and 1s..365d duration, for example 10/m or 5/10m.") from None

    csp_additions = _csp_additions(overrides)
    config = {
        "CORE_CONFIG": {"CORE": core_config},
        "BASE_DIR": base_dir,
        "SECRET_KEY": _secret_key(),
        "DEBUG": IS_DEV,
        "ALLOWED_HOSTS": configured_hosts,
        "CSRF_TRUSTED_ORIGINS": trusted_origins,
        "TIME_ZONE": env("TIME_ZONE", "UTC"),
        "LANGUAGE_CODE": env("LANGUAGE_CODE", "en-us"),
        "USE_I18N": True,
        "USE_TZ": True,
        "SITE_ID": 1,
        "DEFAULT_AUTO_FIELD": "django.db.models.BigAutoField",
        "ROOT_URLCONF": "config.urls",
        "WSGI_APPLICATION": "config.wsgi.application",
        "ASGI_APPLICATION": "config.asgi.application",
        "INSTALLED_APPS": apps,
        "MIDDLEWARE": middleware,
        "TEMPLATES": [{
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "DIRS": [base_dir / "templates"],
            "APP_DIRS": True,
            "OPTIONS": {
                "context_processors": [
                    "django.template.context_processors.request",
                    "django.contrib.auth.context_processors.auth",
                    "django.contrib.messages.context_processors.messages",
                    "django.template.context_processors.csp",
                ],
            },
        }],
        "DATABASES": _database(base_dir),
        "CACHES": _cache(rate_limiting_enabled=rate_limiting_enabled),
        "STATIC_URL": "/static/",
        "STATIC_ROOT": static_dir,
        "STORAGES": {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"}, "staticfiles": {"BACKEND": _staticfiles_backend()}, "private": {"BACKEND": "did_djcore.private_media.PrivateMediaStorage"}},
        "MEDIA_URL": "/media/",
        "MEDIA_ROOT": media_dir,
        "CORE_PRIVATE_MEDIA_ROOT": Path(env("CORE_PRIVATE_MEDIA_ROOT", str(base_dir.parent / (base_dir.name + "_private_media")))).expanduser().resolve(),
        "CORE_PRIVATE_MEDIA_CHECKS": env_bool("CORE_PRIVATE_MEDIA_CHECKS", True),
        "DATA_UPLOAD_MAX_MEMORY_SIZE": env_int("MAX_UPLOAD_BYTES", 10 * 1024 * 1024),
        "FILE_UPLOAD_MAX_MEMORY_SIZE": env_int("MAX_MEMORY_UPLOAD_BYTES", 10 * 1024 * 1024),
        "DATA_UPLOAD_MAX_NUMBER_FIELDS": env_int("MAX_UPLOAD_FIELDS", 1000),
        "DATA_UPLOAD_MAX_NUMBER_FILES": env_int("MAX_UPLOAD_FILES", 100),
        "CORE_PERMISSIONS_POLICY": _safe_header_value("CORE_PERMISSIONS_POLICY", "camera=(), microphone=(), geolocation=(), payment=(), usb=()"),
        "CORE_PRIVATE_RESPONSE_CACHE_CONTROL": _private_cache_control(),
        "AUTH_USER_MODEL": core_config["AUTH_USER_MODEL"],
        "LOGIN_URL": env("LOGIN_URL", "/auth/login/"),
        "LOGIN_REDIRECT_URL": env("LOGIN_REDIRECT_URL", "/dashboard/"),
        "LOGOUT_REDIRECT_URL": env("LOGOUT_REDIRECT_URL", "/auth/login/"),
        "AUTHENTICATION_BACKENDS": [
            "did_djcore.auth.backends.EmailBackend",
        ],
        "PASSWORD_HASHERS": [
            "django.contrib.auth.hashers.Argon2PasswordHasher",
            "django.contrib.auth.hashers.PBKDF2PasswordHasher",
            "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
        ],
        "PASSWORD_RESET_TIMEOUT": core_config["AUTH_RESET_SECONDS"],
        "PASSWORD_MIN_LENGTH": core_config["PASSWORD_MIN_LENGTH"],
        "AUTH_PASSWORD_VALIDATORS": [
            {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
            {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": core_config["PASSWORD_MIN_LENGTH"]}},
            {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
            {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
        ],
        **security,
        **_csp(csp_additions),
        **_email(),
        **_logging(base_dir),
    }

    if cors_enabled:
        config.update({
            "CORS_ALLOWED_ORIGINS": cors_origins,
            "CORS_ALLOW_CREDENTIALS": cors_allow_credentials,
            "CORS_URLS_REGEX": r"^/api/.*$",
        })

    config["MIDDLEWARE"].insert(1, "did_djcore.http.SecurityHeadersMiddleware")

    if api_enabled:
        config.update(_api_settings(core_config, config["SECRET_KEY"]))

    # Project can override any setting by defining CORE_OVERRIDES before import
    # through a bootstrap wrapper, or by normal assignment after `import *`.
    external = globals().get("CORE_OVERRIDES")
    if isinstance(external, dict):
        config = deep_merge(config, external)

    if overrides:
        config = deep_merge(config, overrides)

    # Explicit project additions are always done after package defaults.
    config["INSTALLED_APPS"] = list(config["INSTALLED_APPS"])
    config["MIDDLEWARE"] = list(config["MIDDLEWARE"])

    from ..config.validation import rate_configuration_checks
    rate_errors = rate_configuration_checks(config)
    if rate_errors:
        raise ValueError("; ".join(item.msg for item in rate_errors))
    config.setdefault("CORE_ACCOUNT_LIFECYCLE_ENABLED", env_bool("CORE_ACCOUNT_LIFECYCLE_ENABLED", False))
    config.setdefault("CORE_PASSWORD_CHANGE_FIELD", env("CORE_PASSWORD_CHANGE_FIELD", ""))
    if config["CORE_ACCOUNT_LIFECYCLE_ENABLED"]:
        config["MIDDLEWARE"].append("did_djcore.auth.lifecycle.PasswordLifecycleMiddleware")
        if api_enabled:
            config["REST_FRAMEWORK"]["DEFAULT_AUTHENTICATION_CLASSES"] = tuple(
                "did_djcore.auth.lifecycle_authentication.LifecycleJWTAuthentication"
                if item == "rest_framework_simplejwt.authentication.JWTAuthentication" else item
                for item in config["REST_FRAMEWORK"]["DEFAULT_AUTHENTICATION_CLASSES"]
            )
    config.setdefault("CORE_RATE_LIMIT_LOG_EVENTS", env_bool("CORE_RATE_LIMIT_LOG_EVENTS", False))
    config.setdefault("CORE_REQUEST_ID_ENABLED", env_bool("CORE_REQUEST_ID_ENABLED", False))
    if config["CORE_REQUEST_ID_ENABLED"]:
        correlation_middleware = "did_djcore.observability.RequestIDMiddleware"
        config["MIDDLEWARE"] = [correlation_middleware, *(
            item for item in config["MIDDLEWARE"] if item != correlation_middleware
        )]
    return config


def _role_redirects() -> dict[str, str]:
    result = {}
    raw = os.getenv("AUTH_ROLE_REDIRECTS", "")
    for pair in raw.split(","):
        if "=" in pair:
            role, target = pair.split("=", 1)
            if role.strip() and target.strip():
                result[role.strip()] = target.strip()
    return result


def _api_settings(core: dict, secret_key: str) -> dict:
    from datetime import timedelta

    jwt_signing_key = env("JWT_SIGNING_KEY", None) or secret_key

    return {
        "REST_FRAMEWORK": {
            "NUM_PROXIES": 0,
            "DEFAULT_AUTHENTICATION_CLASSES": (
                "rest_framework_simplejwt.authentication.JWTAuthentication",
                    *(("did_djcore.auth.api_keys.APIKeyAuthentication",) if core.get("ENABLE_API_KEYS", False) else ()),
            ),
            "DEFAULT_PERMISSION_CLASSES": (
                "rest_framework.permissions.IsAuthenticated",
                "did_djcore.auth.api_keys.APIKeyScopePermission",
            ),
            "EXCEPTION_HANDLER": "did_djcore.auth.api.api_exception_handler",
            "DEFAULT_THROTTLE_CLASSES": (
                "did_djcore.auth.throttling.PublicRateThrottle",
                "did_djcore.auth.throttling.AuthenticatedRateThrottle",
            ),
            "DEFAULT_THROTTLE_RATES": {
                "api_public": core["API_PUBLIC_RATE"],
                "api_authenticated": core["API_AUTHENTICATED_RATE"],
                "api_login": core["API_LOGIN_RATE"],
                "api_register": core["API_REGISTER_RATE"],
                "api_reset": core["API_RESET_RATE"],
            },
        },
        "SIMPLE_JWT": {
            "ACCESS_TOKEN_LIFETIME": timedelta(minutes=core["JWT_ACCESS_MINUTES"]),
            "REFRESH_TOKEN_LIFETIME": timedelta(days=core["JWT_REFRESH_DAYS"]),
            "ROTATE_REFRESH_TOKENS": True,
            "BLACKLIST_AFTER_ROTATION": True,
            "CHECK_REVOKE_TOKEN": True,
            "TOKEN_REFRESH_SERIALIZER": (
                "did_djcore.auth.api.RevocationAwareTokenRefreshSerializer"
            ),
            "AUTH_HEADER_TYPES": ("Bearer",),
            "ALGORITHM": core["JWT_ALGORITHM"],
            "SIGNING_KEY": jwt_signing_key,
        },
    }
