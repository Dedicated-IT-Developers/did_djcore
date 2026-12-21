import traceback

import pytest
from django.core.exceptions import ImproperlyConfigured

from did_djcore.config.env import env_bool, env_int, load_environment
from did_djcore.config.validation import configuration_checks, validate_settings
from did_djcore.settings import builder


def production():
    return {
        "CORE_CONFIG": {"CORE": {"ENV": "prod", "ENABLE_RATE_LIMITING": True, "REDIS_REQUIRED": True}},
        "SECRET_KEY": "abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "ALLOWED_HOSTS": ["example.test"], "DEBUG": False,
        "SECURE_SSL_REDIRECT": True, "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True, "SECURE_HSTS_SECONDS": 31536000,
        "SECURE_CSP": {"default-src": ["'self'"]},
        "CACHES": {"default": {"BACKEND": "django_redis.cache.RedisCache"}},
        "DATABASES": {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": "app"}},
    }


def test_production_secret_compatibility_and_empty_rejection():
    values = production()
    assert validate_settings(values) == []
    values["SECRET_KEY"] = "legacy-short-key"
    assert [item.id for item in validate_settings(values)] == ["core.W003"]
    values["SECRET_KEY"] = "  "
    with pytest.raises(ImproperlyConfigured, match="core.E013"):
        validate_settings(values)


@pytest.mark.parametrize("key,value,code", [
    ("DEBUG", True, "core.E014"),
    ("SESSION_COOKIE_SECURE", False, "core.E014"),
    ("ALLOWED_HOSTS", ["*"], "core.E015"),
    ("CORS_ALLOWED_ORIGINS", ["https://*.example.test"], "core.E017"),
    ("SECURE_HSTS_SECONDS", 0, "core.E021"),
    ("SECURE_HSTS_PRELOAD", True, "core.E023"),
])
def test_effective_security_overrides(key, value, code):
    values = production()
    values[key] = value
    with pytest.raises(ImproperlyConfigured, match=code):
        validate_settings(values)


def test_report_only_is_warning_not_silent_breaking_change():
    values = production()
    values["SECURE_CSP"] = {}
    values["SECURE_CSP_REPORT_ONLY"] = {"default-src": ["'self'"]}
    assert "core.W004" in [item.id for item in validate_settings(values)]


def test_fail_open_override_rejected():
    values = production()
    values["CORE_CONFIG"]["CORE"]["RATE_LIMIT_FAIL_CLOSED"] = False
    assert "core.E016" in [item.id for item in configuration_checks(values)]


def test_dotenv_keeps_process_precedence(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text("PHASE1_VALUE=file\nPHASE1_OTHER=file\n")
    monkeypatch.setenv("DJANGO_BASE_DIR", str(tmp_path))
    monkeypatch.setenv("PHASE1_VALUE", "process")
    monkeypatch.delenv("PHASE1_OTHER", raising=False)
    load_environment()
    import os
    assert os.environ["PHASE1_VALUE"] == "process"
    assert os.environ.pop("PHASE1_OTHER") == "file"


@pytest.mark.parametrize("parser", [env_bool, env_int])
def test_parser_errors_do_not_disclose_input(monkeypatch, parser):
    monkeypatch.setenv("PHASE1_VALUE", "credential-do-not-show")
    with pytest.raises(ValueError) as caught:
        parser("PHASE1_VALUE", 1)
    assert "credential-do-not-show" not in "".join(traceback.format_exception(caught.value))


def test_invalid_database_port_is_redacted(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "postgres://user:secret@localhost:password/db")
    with pytest.raises(ValueError) as caught:
        builder._database(tmp_path)
    assert "password" not in "".join(traceback.format_exception(caught.value))


def test_role_redirect_precedence_is_unchanged(monkeypatch):
    monkeypatch.setenv("AUTH_ROLE_REDIRECTS", "staff=/one,invalid,staff=/two,student=/learn")
    values = builder.build_settings({"CORE_CONFIG": {"CORE": {"AUTH_ROLE_REDIRECTS": {"staff": "/override"}}}})
    assert values["CORE_CONFIG"]["CORE"]["AUTH_ROLE_REDIRECTS"] == {"staff": "/override", "student": "/learn"}


def test_disabled_api_does_not_install_optional_components(monkeypatch):
    monkeypatch.setenv("CORE_ENABLE_API", "false")
    values = builder.build_settings()
    assert "REST_FRAMEWORK" not in values
    assert "rest_framework" not in values["INSTALLED_APPS"]


def test_invitation_rate_invalid_at_startup(monkeypatch):
    monkeypatch.setenv("AUTH_INVITATION_NETWORK_RATE", "5/0m")
    with pytest.raises(ValueError, match="AUTH_INVITATION_NETWORK_RATE"):
        builder.build_settings()

@pytest.mark.parametrize('key', ['CSRF_TRUSTED_ORIGINS', 'CORS_ALLOWED_ORIGINS', 'CORE_CSP_SCRIPT_SRC'])
def test_origin_errors_hide_credentials(monkeypatch, key):
    monkeypatch.setenv(key, 'https://user:credential-do-not-show@example.test')
    with pytest.raises(ValueError) as caught:
        builder.build_settings()
    assert 'credential-do-not-show' not in ''.join(traceback.format_exception(caught.value))


def test_whitespace_production_secret_rejected(monkeypatch):
    monkeypatch.setattr(builder, 'IS_PROD', True)
    monkeypatch.setenv('SECRET_KEY', '  ')
    with pytest.raises(RuntimeError, match='SECRET_KEY is required'):
        builder._secret_key()


def test_foundation_documentation_is_routed():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert (root / 'docs/MAINTAINERS.md').is_file()
    assert 'FOUNDATION.md' in (root / 'did_djcore/guided_docs/START-HERE.md').read_text()
    assert 'docs/MAINTAINERS.md' in (root / 'AGENTS.md').read_text()
