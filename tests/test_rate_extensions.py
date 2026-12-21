"""Phase 3 local contracts; these tests do not prove Redis concurrency."""
from types import SimpleNamespace

import pytest
from django.core.cache import cache, caches
from django.test import Client, override_settings
from django.utils.crypto import salted_hmac
from rest_framework.test import APIClient, APIRequestFactory

from did_djcore.auth import rate_limit as limiter
from did_djcore.auth.throttling import LoginRateThrottle
from did_djcore.config.validation import rate_configuration_checks
from did_djcore.settings.builder import build_settings


@pytest.fixture(autouse=True)
def empty_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.parametrize("rate,expected", [
    ("10/s", (10, 1)), ("10/m", (10, 60)), ("10/h", (10, 3600)),
    ("10/d", (10, 86400)), ("5/10m", (5, 600)), ("20/5m", (20, 300)),
    ("100/30s", (100, 30)), ("1/365d", (1, 31536000)),
    (" 10 / 02m ", (10, 120)), ("2147483647/s", (2147483647, 1)),
])
def test_package_rate_formats(rate, expected):
    assert limiter.parse_rate(rate) == expected


@pytest.mark.parametrize("rate", [
    "0/m", "1/0m", "-1/m", "1/-5m", "1/1.5m", "1/366d", "1/31536001s",
    "2147483648/s", "1/M", "1/ms", "1/min", "1/1min", "1/w", "", None,
    123, [], "sensitive-config-value", "1" * 200 + "/s",
])
def test_invalid_rate_is_bounded_and_redacted(rate):
    with pytest.raises(ValueError) as error:
        limiter.parse_rate(rate)
    assert "sensitive-config-value" not in str(error.value)
    assert "5/10m" in str(error.value)


@pytest.mark.parametrize("rate,expected", [
    ("10/sec", (10, 1)), ("10/min", (10, 60)), ("10/hour", (10, 3600)),
    ("10/day", (10, 86400)), ("10/minute", (10, 60)), ("5/10m", (5, 600)),
    ("100/30s", (100, 30)),
])
def test_package_drf_adapter(rate, expected):
    assert LoginRateThrottle.parse_rate(None, rate) == expected


def test_fixed_window_boundaries_and_legacy_keys(monkeypatch):
    monkeypatch.setattr(limiter.time, "time", lambda: 599.9)
    assert limiter.consume("boundary", "1/10m") == (True, 1)
    assert limiter.consume("boundary", "1/10m") == (False, 1)
    digest = salted_hmac("did_djcore.rate_limit", "boundary", algorithm="sha256").hexdigest()
    assert cache.get(f"core-rate:{digest}:0") == 2
    monkeypatch.setattr(limiter.time, "time", lambda: 600)
    assert limiter.consume("boundary", "1/10m") == (True, 600)


@pytest.mark.parametrize("fail_closed,env,expected", [
    (True, "dev", False), (False, "dev", True), (False, "prod", False),
])
def test_first_attempt_outage_policy_and_redaction(monkeypatch, caplog, fail_closed, env, expected):
    def broken(*args):
        raise RuntimeError("secret-cache-credential")
    monkeypatch.setattr(limiter, "_first_attempt", broken)
    with override_settings(CORE_CONFIG={"CORE": {"ENV": env, "RATE_LIMIT_FAIL_CLOSED": fail_closed}}):
        result = limiter.consume("private@example.com", "5/10m", mode="first_attempt")
    assert result == ((True, 0) if expected else (False, 600))
    assert "secret-cache-credential" not in caplog.text
    assert "private@example.com" not in caplog.text


def test_first_attempt_does_not_fall_back_to_locmem():
    assert limiter.consume("key", "5/10m", mode="first_attempt") == (False, 600)


def test_first_attempt_eval_contract_and_private_namespace(monkeypatch):
    settings = {"default": {"BACKEND": "django_redis.cache.RedisCache", "LOCATION": "redis://127.0.0.1:6399/0", "KEY_PREFIX": "test-prefix"}}
    calls = []
    def evaluate(*args):
        calls.append(args)
        return [6, 599001]
    with override_settings(CACHES=settings):
        backend = caches["default"]
        monkeypatch.setattr(backend.client, "get_client", lambda **kwargs: SimpleNamespace(eval=evaluate))
        assert limiter.consume("private@example.com:token", "5/10m", mode="first_attempt") == (False, 600)
    assert len(calls) == 1
    script, keys, key, duration, limit = calls[0]
    assert keys == 1 and duration == 600000 and limit == 5
    assert key.startswith("test-prefix:1:core-rate:fa:v1:")
    assert key.endswith(":5:600") and "private" not in key and "token" not in key
    assert "PTTL" in script


def test_environment_modes_and_effective_override_validation(monkeypatch):
    defaults = build_settings()["CORE_CONFIG"]["CORE"]
    assert defaults["RATE_LIMIT_WINDOW_MODE"] == "fixed"
    assert defaults["API_RATE_LIMIT_WINDOW_MODE"] == "sliding"
    monkeypatch.setenv("AUTH_LOGIN_RATE", "5/10m")
    monkeypatch.setenv("API_LOGIN_RATE", "20/5m")
    config = build_settings()
    assert config["REST_FRAMEWORK"]["DEFAULT_THROTTLE_RATES"]["api_login"] == "20/5m"
    monkeypatch.setenv("CORE_RATE_LIMIT_WINDOW_MODE", "first_attempt")
    with pytest.raises(ValueError, match="First-attempt windows require"):
        build_settings()
    monkeypatch.setenv("CORE_ENABLE_REDIS", "true")
    monkeypatch.setenv("CORE_REDIS_REQUIRED", "true")
    assert build_settings()["CORE_CONFIG"]["CORE"]["RATE_LIMIT_WINDOW_MODE"] == "first_attempt"
    with pytest.raises(ValueError, match="must be fixed or first_attempt"):
        build_settings({"CORE_CONFIG": {"CORE": {"RATE_LIMIT_WINDOW_MODE": "secret-mode"}}})
    monkeypatch.setenv("API_LOGIN_RATE", "secret-api-rate")
    with pytest.raises(ValueError) as error:
        build_settings()
    assert "secret-api-rate" not in str(error.value)


def test_effective_rate_checks_without_service_access():
    config = {"CORE_CONFIG": {"CORE": {"API_RATE_LIMIT_WINDOW_MODE": "first_attempt", "AUTH_LOGIN_RATE": "bad"}}}
    assert {e.id for e in rate_configuration_checks(config)} == {"core.E028", "core.E029"}


def test_drf_cache_keys_are_hmac_protected_and_scoped():
    request = APIRequestFactory().post("/", {}, REMOTE_ADDR="203.0.113.41")
    throttle = LoginRateThrottle()
    key = throttle.get_cache_key(request, None)
    assert key.startswith("core-throttle:v2:")
    assert "203.0.113.41" not in key
    assert key == throttle.get_cache_key(request, None)
    throttle.scope = "api_register"
    assert key != throttle.get_cache_key(request, None)


def test_drf_outage_wait_is_safe(monkeypatch):
    throttle = LoginRateThrottle()
    monkeypatch.setattr(throttle.cache, "get", lambda *args: (_ for _ in ()).throw(RuntimeError("secret")))
    assert not throttle.allow_request(APIRequestFactory().post("/"), None)
    assert throttle.wait() == throttle.duration


def test_drf_first_attempt_adapter_and_retry(monkeypatch):
    calls = []
    def consume(*args, **kwargs):
        calls.append((args, kwargs))
        return False, 127
    monkeypatch.setattr("did_djcore.auth.throttling.consume", consume)
    with override_settings(CORE_CONFIG={"CORE": {"API_RATE_LIMIT_WINDOW_MODE": "first_attempt"}},
                           REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"api_login": "5/10m"}}):
        throttle = LoginRateThrottle()
        assert not throttle.allow_request(APIRequestFactory().post("/"), None)
        assert throttle.wait() == 127
    assert calls[0][0][1] == "5/600s"
    assert calls[0][1] == {"mode": "first_attempt"}


@pytest.mark.django_db
@pytest.mark.parametrize("api", [False, True])
def test_multiminute_login_identifier_limit_across_ips(api):
    with override_settings(CORE_CONFIG={"CORE": {"AUTH_LOGIN_RATE": "100/10m", "AUTH_LOGIN_IDENTIFIER_RATE": "1/10m"}}):
        client = APIClient() if api else Client()
        path = "/api/auth/login/" if api else "/auth/login/"
        payload = {"email": "absent@example.com", "password": "wrong-password"}
        first = client.post(path, payload, REMOTE_ADDR="198.51.100.1")
        second = client.post(path, payload, REMOTE_ADDR="198.51.100.2")
    assert first.status_code in (200, 401)
    assert second.status_code == 429
    assert 1 <= int(second["Retry-After"]) <= 600


@pytest.mark.django_db
@pytest.mark.parametrize("api", [False, True])
def test_first_attempt_unavailable_blocks_auth_transport(api):
    with override_settings(CORE_CONFIG={"CORE": {"RATE_LIMIT_WINDOW_MODE": "first_attempt"}}):
        client = APIClient() if api else Client()
        path = "/api/auth/login/" if api else "/auth/login/"
        response = client.post(path, {"email": "absent@example.com", "password": "wrong-password"})
    assert response.status_code == 429
    assert int(response["Retry-After"]) == 60
