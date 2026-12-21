import asyncio
import json
import logging
from logging.handlers import RotatingFileHandler

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from did_djcore.auth.audit import JSONAuditFormatter, audit, audit_on_commit
from did_djcore.observability import CorrelationFilter, RequestIDMiddleware, request_id_context, valid_request_id
from did_djcore.settings.builder import _logging, build_settings


@pytest.fixture(autouse=True)
def clean_log_environment(monkeypatch):
    for name in ("CORE_LOG_FORMAT", "CORE_LOG_FILE", "CORE_LOG_MAX_BYTES", "CORE_LOG_BACKUP_COUNT",
                 "CORE_REQUEST_ID_ENABLED", "CORE_RATE_LIMIT_LOG_EVENTS"):
        monkeypatch.delenv(name, raising=False)


def test_defaults_and_opt_in(monkeypatch, tmp_path):
    config = build_settings()
    assert config["CORE_REQUEST_ID_ENABLED"] is False
    assert config["CORE_RATE_LIMIT_LOG_EVENTS"] is False
    logging_config = config["LOGGING"]
    assert logging_config["handlers"]["console"]["formatter"] == "default"
    assert logging_config["handlers"]["security_console"]["formatter"] == "security"
    assert "rotating_file" not in logging_config["handlers"]
    assert "filters" not in logging_config
    monkeypatch.setenv("CORE_REQUEST_ID_ENABLED", "true")
    monkeypatch.setenv("CORE_LOG_FORMAT", "json")
    config = build_settings()
    assert config["MIDDLEWARE"][0] == "did_djcore.observability.RequestIDMiddleware"
    assert config["LOGGING"]["handlers"]["console"]["formatter"] == "security"


@pytest.mark.parametrize("value", [None, "", "abc", "A" * 32, "a" * 33, "a" * 31, "a" * 32 + "\n", "secret cookie"])
def test_invalid_ids(value):
    assert valid_request_id(value) is None


def test_proxy_boundary_and_cleanup(settings):
    settings.CORE_CONFIG = {"CORE": {"TRUST_PROXY": True, "TRUSTED_PROXY_CIDRS": ["10.0.0.0/8"]}}
    supplied = "a" * 32
    observed = []
    def view(request):
        record = logging.makeLogRecord({"msg": "request_complete"})
        CorrelationFilter().filter(record)
        observed.append(record.request_id)
        assert request_id_context.get() == request.request_id
        return HttpResponse()
    middleware = RequestIDMiddleware(view)
    factory = RequestFactory()
    trusted = middleware(factory.get("/", REMOTE_ADDR="10.0.0.2", HTTP_X_REQUEST_ID=supplied))
    assert trusted["X-Request-ID"] == supplied
    for peer, value in (("192.0.2.1", supplied), ("10.0.0.2", "bad\nheader"), ("bad-peer", supplied)):
        response = middleware(factory.get("/", REMOTE_ADDR=peer, HTTP_X_REQUEST_ID=value))
        assert valid_request_id(response["X-Request-ID"])
        assert response["X-Request-ID"] != supplied
    assert len(observed) == 4
    assert request_id_context.get() is None
    def fail(request):
        raise RuntimeError("view failure")
    with pytest.raises(RuntimeError):
        RequestIDMiddleware(fail)(factory.get("/"))
    assert request_id_context.get() is None


def test_async_concurrent_isolation(settings):
    settings.CORE_CONFIG = {"CORE": {}}
    async def run():
        seen = []
        async def view(request):
            before = request_id_context.get()
            await asyncio.sleep(0)
            assert request_id_context.get() == before == request.request_id
            seen.append(before)
            return HttpResponse()
        handler = RequestIDMiddleware(view)
        responses = await asyncio.gather(*(handler(RequestFactory().get("/")) for _ in range(30)))
        assert len(set(seen)) == 30
        assert {item["X-Request-ID"] for item in responses} == set(seen)
        assert request_id_context.get() is None
    asyncio.run(run())
    assert request_id_context.get() is None


def test_audit_redacts_before_external_handler_and_json(monkeypatch):
    records = []
    class Capture(logging.Handler):
        def emit(self, record):
            records.append(record)
    logger = logging.getLogger("core.security")
    monkeypatch.setattr(logger, "handlers", [Capture()])
    request = RequestFactory().post("/auth/password-reset-confirm/uid/credential/?token=secret",
                                   HTTP_X_REQUEST_ID="raw-secret", HTTP_AUTHORIZATION="Bearer secret")
    audit("password_change_success", request, extra={"nested": {"password": "secret", "cookies": "secret"},
          "object": object(), "authorization": "secret", "email": "private@example.com"})
    payload = records[0].audit
    assert payload["nested"]["password"] == "[REDACTED]"
    assert payload["request_id"] is None
    output = JSONAuditFormatter().format(records[0])
    assert "secret" not in output and "credential" not in output and "private@example.com" not in output
    assert "[REDACTED]" in output
    record = logging.makeLogRecord({"msg": "password=secret token=secret", "exc_info": None})
    assert json.loads(JSONAuditFormatter().format(record))["event"] == "application_log"
    record.audit = {"event": "password=secret", "headers": {"Authorization": "secret"}}
    assert "secret" not in JSONAuditFormatter().format(record)
    class SecretObject:
        def __str__(self):
            raise AssertionError("Objects must not be stringified")
    record = logging.makeLogRecord({"msg": SecretObject(), "audit": {"path": SecretObject(), "email": SecretObject()}})
    assert json.loads(JSONAuditFormatter().format(record))["event"] == "application_log"


def test_handler_failure_is_best_effort(monkeypatch):
    class Broken(logging.Handler):
        def emit(self, record):
            raise RuntimeError("sink credential detail")
    monkeypatch.setattr(logging.getLogger("core.security"), "handlers", [Broken()])
    audit("login_success")  # must neither propagate nor recursively log


@pytest.mark.django_db(transaction=True)
def test_commit_events_discarded_on_rollback(monkeypatch):
    from django.db import transaction
    from importlib import import_module
    module = import_module("did_djcore.auth.audit")
    events = []
    monkeypatch.setattr(module, "audit", lambda *args, **kwargs: events.append((args, kwargs)))
    with pytest.raises(RuntimeError):
        with transaction.atomic():
            audit_on_commit("api_key_created", 123)
            raise RuntimeError()
    assert not events
    with transaction.atomic():
        audit_on_commit("api_key_created", 123)
        assert not events
    assert events[0][0] == ("api_key_created",)


def test_file_logging_rotation_and_no_secret(monkeypatch, tmp_path):
    destination = tmp_path / "audit.log"
    monkeypatch.setenv("CORE_LOG_FILE", str(destination))
    monkeypatch.setenv("CORE_LOG_MAX_BYTES", "1024")
    monkeypatch.setenv("CORE_LOG_BACKUP_COUNT", "2")
    config = _logging(tmp_path)["LOGGING"]
    spec = config["handlers"]["rotating_file"]
    handler = RotatingFileHandler(spec["filename"], maxBytes=spec["maxBytes"], backupCount=spec["backupCount"],
                                  encoding="utf-8", delay=True)
    handler.setFormatter(JSONAuditFormatter())
    assert not destination.exists()
    try:
        for _ in range(50):
            record = logging.makeLogRecord({"msg": "login_success", "audit": {"password": "secret"}})
            handler.handle(record)
    finally:
        handler.close()
    assert destination.exists() and (tmp_path / "audit.log.1").exists()
    assert len(list(tmp_path.glob("audit.log*"))) <= 3
    assert all("secret" not in p.read_text(encoding="utf-8") for p in tmp_path.glob("audit.log*"))


@pytest.mark.parametrize("name,value", [("CORE_LOG_FORMAT", "secret"), ("CORE_LOG_FILE", "secret.log"),
    ("CORE_LOG_MAX_BYTES", "secret"), ("CORE_LOG_MAX_BYTES", "0"), ("CORE_LOG_BACKUP_COUNT", "101")])
def test_invalid_logging_configuration_is_redacted(monkeypatch, tmp_path, name, value):
    monkeypatch.setenv("CORE_LOG_FILE", str(tmp_path / "audit.log"))
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError) as caught:
        _logging(tmp_path)
    assert "secret" not in str(caught.value)


def test_public_file_location_rejected(monkeypatch, tmp_path):
    (tmp_path / "media").mkdir()
    monkeypatch.setenv("CORE_LOG_FILE", str(tmp_path / "media" / "audit.log"))
    with pytest.raises(ValueError):
        _logging(tmp_path)


def test_rate_events_opt_in_and_outage_privacy(settings, monkeypatch):
    from did_djcore.auth import rate_limit
    from importlib import import_module
    module = import_module("did_djcore.auth.audit")
    events = []
    monkeypatch.setattr(module, "audit", lambda *args, **kwargs: events.append((args, kwargs)))
    def broken(*args, **kwargs):
        raise RuntimeError("redis://user:secret@host")
    monkeypatch.setattr(rate_limit.cache, "add", broken)
    settings.CORE_CONFIG = {"CORE": {"ENV": "prod", "RATE_LIMIT_FAIL_CLOSED": True}}
    settings.CORE_RATE_LIMIT_LOG_EVENTS = False
    assert rate_limit.consume("private@example.com", "1/m") == (False, 60)
    assert not events
    settings.CORE_RATE_LIMIT_LOG_EVENTS = True
    assert rate_limit.consume("private@example.com", "1/m") == (False, 60)
    assert events == [(("rate_limit_unavailable",), {"level": "warning", "extra": {"allowed": False}})]


@pytest.mark.django_db(transaction=True)
def test_password_commit_audit_and_handler_failure(monkeypatch):
    from django.contrib.auth import get_user_model
    from django.db import transaction
    from did_djcore.auth.services import change_password
    events = []
    class Capture(logging.Handler):
        def emit(self, record):
            events.append(record.audit["event"])
    logger = logging.getLogger("core.security")
    monkeypatch.setattr(logger, "handlers", [Capture()])
    user = get_user_model().objects.create_user(email="logging@example.com", password="Old-long-password-123!", is_active=True)
    with pytest.raises(RuntimeError):
        with transaction.atomic():
            change_password(request=None, user=user, password="New-long-password-123!")
            assert not events
            raise RuntimeError()
    user.refresh_from_db()
    assert user.check_password("Old-long-password-123!") and not events
    class Broken(logging.Handler):
        def emit(self, record):
            raise RuntimeError("sink secret")
    monkeypatch.setattr(logger, "handlers", [Broken()])
    change_password(request=None, user=user, password="New-long-password-123!")
    user.refresh_from_db()
    assert user.check_password("New-long-password-123!")


@pytest.mark.django_db
def test_session_api_and_hybrid_correlation(settings, monkeypatch):
    from django.contrib.auth import get_user_model
    from django.test import Client
    from rest_framework.test import APIClient
    settings.CORE_REQUEST_ID_ENABLED = True
    settings.MIDDLEWARE = ["did_djcore.observability.RequestIDMiddleware", *settings.MIDDLEWARE]
    user = get_user_model().objects.create_user(email="transport@example.com", password="Long-password-123!", is_active=True)
    records = []
    class Capture(logging.Handler):
        def emit(self, record):
            records.append(record.audit)
    monkeypatch.setattr(logging.getLogger("core.security"), "handlers", [Capture()])
    client = Client()
    response = client.post("/auth/login/", {"email": user.email, "password": "Long-password-123!"})
    assert response.status_code == 302
    assert records[-1]["event"] == "login_success"
    assert records[-1]["request_id"] == response["X-Request-ID"]
    api = APIClient()
    response = api.post("/api/auth/login/", {"email": user.email, "password": "Long-password-123!"})
    assert response.status_code == 200
    assert records[-1]["event"] == "api_login_success"
    assert records[-1]["request_id"] == response["X-Request-ID"]
    # Hybrid session requests use the same outer correlation middleware.
    api.force_login(user)
    assert valid_request_id(api.get("/auth/change-password/")["X-Request-ID"])
    assert request_id_context.get() is None


def test_cors_exposes_only_for_allowed_origin(settings):
    from did_djcore.http import CORSMiddleware
    settings.CORE_REQUEST_ID_ENABLED = True
    settings.CORS_ALLOWED_ORIGINS = ["https://school.example"]
    middleware = CORSMiddleware(lambda request: HttpResponse())
    good = middleware(RequestFactory().get("/api/profile/", HTTP_ORIGIN="https://school.example"))
    bad = middleware(RequestFactory().get("/api/profile/", HTTP_ORIGIN="https://other.example"))
    assert good["Access-Control-Expose-Headers"] == "X-Request-ID"
    assert "Access-Control-Expose-Headers" not in bad


def test_effective_override_checks(settings, tmp_path):
    from did_djcore.checks import observability_checks
    settings.CORE_REQUEST_ID_ENABLED = True
    settings.MIDDLEWARE = []
    settings.MEDIA_ROOT = str(tmp_path)
    settings.LOGGING_CONFIG = None
    settings.LOGGING = {"handlers": {"rotating_file": {"filename": str(tmp_path / "audit.log")}}}
    assert {item.id for item in observability_checks(None)} == {"core.E036", "core.E037"}
