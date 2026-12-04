from concurrent.futures import ThreadPoolExecutor

import pytest
from django.core.cache import cache
from django.test import override_settings

from did_djcore.auth.rate_limit import _consume, email_key

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


def test_identifier_key_normalizes_email():
    class Request:
        POST = {"email": " Alice@Example.com "}
        GET = {}

    assert email_key()(Request()) == "email:alice@example.com"


def test_identifier_key_uses_casefold_for_unicode_variants():
    class Request:
        POST = {"email": "Straße@example.com"}
        GET = {}

    assert email_key()(Request()) == "email:strasse@example.com"


def test_limiter_key_does_not_expose_identifier():
    from django.core.cache.backends.locmem import LocMemCache
    from django.core.cache import caches

    sensitive = ["sensitive.person@example.com", "account-number-938475"]
    assert _consume("login:" + sensitive[0] + ":" + sensitive[1], "2/m")[0]
    backend = caches["default"]
    assert isinstance(backend, LocMemCache)
    stored_keys = [str(key) for key in backend._cache]
    assert stored_keys
    assert not any(identifier in key for identifier in sensitive for key in stored_keys)


def test_fixed_window_limiter_enforces_quota():
    assert _consume("shared-network", "2/m")[0]
    assert _consume("shared-network", "2/m")[0]
    allowed, retry_after = _consume("shared-network", "2/m")
    assert not allowed
    assert retry_after > 0


def test_distinct_identifiers_have_independent_budgets():
    assert _consume("ip:203.0.113.10:email:one@example.com", "1/m")[0]
    assert _consume("ip:203.0.113.10:email:two@example.com", "1/m")[0]


def test_same_identifier_budget_is_shared_across_client_ips():
    key = "identifier:shared@example.com"
    assert _consume(key, "2/m")[0]
    assert _consume(key, "2/m")[0]
    assert not _consume(key, "2/m")[0]


@pytest.mark.parametrize("fail_closed,expected", [(True, False), (False, True)])
def test_cache_outage_obeys_fail_closed_setting(monkeypatch, fail_closed, expected):
    def unavailable(*args, **kwargs):
        raise RuntimeError("cache unavailable")

    monkeypatch.setattr("did_djcore.auth.rate_limit.cache.add", unavailable)
    with override_settings(CORE_CONFIG={"CORE": {"RATE_LIMIT_FAIL_CLOSED": fail_closed}}):
        allowed, _ = _consume("outage", "3/m")
    assert allowed is expected


def test_concurrent_first_bucket_requests_are_counted(monkeypatch):
    from did_djcore.auth import rate_limit

    cache.clear()
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: rate_limit._consume("race", "5/h")[0], range(32)))
    assert sum(results) == 5


def test_api_rate_limited_response_has_retry_after():
    from did_djcore.auth.api import _rate_limited_response

    response = _rate_limited_response(17)
    assert response.status_code == 429
    assert response["Retry-After"] == "17"
    assert response.data == {"error": "rate_limited"}


def test_django_mailers_configuration_sends_without_deprecation_warning():
    from django.conf import settings
    from django.core.mail import EmailMessage

    assert "MAILERS" in settings._explicit_settings
    assert not any(name.startswith("EMAIL_") for name in settings._explicit_settings)
    assert EmailMessage(
        "subject", "body", "from@example.com", ["to@example.com"]
    ).send() == 1
