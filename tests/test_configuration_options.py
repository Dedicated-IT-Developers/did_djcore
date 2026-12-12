from pathlib import Path

import pytest
from django.http import HttpResponse
from django.test import RequestFactory, override_settings

from did_djcore.http import SecurityHeadersMiddleware, mark_private_response
from did_djcore.settings.builder import _cache, _database, build_settings


def test_database_url_supports_precedence_and_postgres_tls(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://url-user:url-pass@db.example.test:5432/url-db?sslmode=verify-full&connect_timeout=9",
    )
    monkeypatch.setenv("DB_NAME", "explicit-db")
    monkeypatch.delenv("DB_ENGINE", raising=False)
    settings = _database(Path(tmp_path))
    assert settings["default"]["ENGINE"] == "django.db.backends.postgresql"
    assert settings["default"]["NAME"] == "explicit-db"
    assert settings["default"]["USER"] == "url-user"
    assert settings["default"]["OPTIONS"] == {
        "sslmode": "verify-full",
        "connect_timeout": 9,
    }


def test_database_url_supports_mysql_tls_options(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "mysql://user:pass@mysql.example.test/appdb")
    monkeypatch.setenv("DB_SSL_CA", "/run/secrets/mysql-ca.pem")
    monkeypatch.setenv("DB_CONNECT_TIMEOUT", "7")
    settings = _database(Path(tmp_path))
    assert settings["default"]["ENGINE"] == "django.db.backends.mysql"
    assert settings["default"]["OPTIONS"] == {
        "connect_timeout": 7,
        "ssl": {"ca": "/run/secrets/mysql-ca.pem"},
    }


def test_database_url_preserves_sqlite_memory_database(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    settings = _database(Path(tmp_path))
    assert settings["default"]["ENGINE"] == "django.db.backends.sqlite3"
    assert settings["default"]["NAME"] == ":memory:"


def test_redis_configuration_has_prefix_and_socket_options(monkeypatch):
    monkeypatch.setenv("CORE_ENABLE_REDIS", "true")
    monkeypatch.setenv("CORE_REDIS_REQUIRED", "true")
    monkeypatch.setenv("REDIS_KEY_PREFIX", "consumer-test")
    monkeypatch.setenv("REDIS_SOCKET_CONNECT_TIMEOUT", "3")
    monkeypatch.setenv("REDIS_SOCKET_TIMEOUT", "4")
    monkeypatch.setenv("REDIS_HEALTH_CHECK_INTERVAL", "11")
    cache = _cache(rate_limiting_enabled=True)["default"]
    assert cache["KEY_PREFIX"] == "consumer-test"
    assert cache["OPTIONS"]["CONNECTION_POOL_KWARGS"] == {
        "health_check_interval": 11,
        "socket_connect_timeout": 3,
        "socket_timeout": 4,
    }


def test_security_headers_and_private_cache_controls_are_configurable():
    request = RequestFactory().get("/")
    with override_settings(CORE_PERMISSIONS_POLICY="camera=(), geolocation=(self)"):
        response = SecurityHeadersMiddleware(lambda _request: HttpResponse("ok"))(request)
    assert response["Permissions-Policy"] == "camera=(), geolocation=(self)"

    with override_settings(CORE_PRIVATE_RESPONSE_CACHE_CONTROL="private, max-age=30"):
        response = mark_private_response(HttpResponse("secret"))
    assert response["Cache-Control"] == "private, max-age=30"
    assert response["Pragma"] == "no-cache"
    assert "Authorization" in response["Vary"]
    assert "Cookie" in response["Vary"]


@pytest.mark.parametrize(
    "value",
    ("public, max-age=60", "private, s-maxage=60", "max-age=60"),
)
def test_private_cache_controls_reject_public_or_shared_cache_values(monkeypatch, value):
    monkeypatch.setenv("CORE_PRIVATE_RESPONSE_CACHE_CONTROL", value)
    with pytest.raises(ValueError, match="must include"):
        build_settings()

    with override_settings(CORE_PRIVATE_RESPONSE_CACHE_CONTROL=value):
        with pytest.raises(ValueError, match="single-line private/no-cache"):
            mark_private_response(HttpResponse("secret"))


def test_upload_session_and_legacy_hasher_settings_are_built(monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_FIELDS", "33")
    monkeypatch.setenv("MAX_UPLOAD_FILES", "7")
    monkeypatch.setenv("SESSION_COOKIE_AGE", "600")
    monkeypatch.setenv("CSRF_COOKIE_AGE", "900")
    settings = build_settings()
    assert settings["DATA_UPLOAD_MAX_NUMBER_FIELDS"] == 33
    assert settings["DATA_UPLOAD_MAX_NUMBER_FILES"] == 7
    assert settings["SESSION_COOKIE_AGE"] == 600
    assert settings["CSRF_COOKIE_AGE"] == 900
    assert "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher" in settings["PASSWORD_HASHERS"]


def test_public_registration_and_activation_resend_environment_switches(monkeypatch):
    monkeypatch.setenv("AUTH_PUBLIC_REGISTRATION_ENABLED", "false")
    monkeypatch.setenv("AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED", "0")
    settings = build_settings()
    core = settings["CORE_CONFIG"]["CORE"]
    assert core["AUTH_PUBLIC_REGISTRATION_ENABLED"] is False
    assert core["AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED"] is False


def test_invitation_network_budget_is_configurable(monkeypatch):
    monkeypatch.setenv("AUTH_INVITATION_NETWORK_RATE", "120/m")
    settings = build_settings()
    assert settings["CORE_CONFIG"]["CORE"]["AUTH_INVITATION_NETWORK_RATE"] == "120/m"
