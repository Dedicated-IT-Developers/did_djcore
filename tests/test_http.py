from io import BytesIO

import pytest
from django.core.handlers.asgi import ASGIRequest
from django.test import RequestFactory, override_settings

from did_djcore.http import TrustedProxyClientIPMiddleware


pytestmark = pytest.mark.django_db


def _settings():
    return {
        "CORE_CONFIG": {
            "CORE": {
                "TRUST_PROXY": True,
                "TRUSTED_PROXY_CIDRS": ["10.0.0.0/8"],
            }
        }
    }


def test_wsgi_trusted_proxy_resolves_client_and_scheme():
    request = RequestFactory().get(
        "/",
        HTTP_X_FORWARDED_FOR="198.51.100.9, 10.0.0.3",
        HTTP_X_FORWARDED_PROTO="https",
    )
    request.META["REMOTE_ADDR"] = "10.0.0.2"
    captured = {}

    def get_response(value):
        captured["request"] = value
        return value

    with override_settings(**_settings()):
        TrustedProxyClientIPMiddleware(get_response)(request)

    assert captured["request"].META["REMOTE_ADDR"] == "198.51.100.9"
    assert captured["request"].scheme == "https"


def test_asgi_trusted_proxy_updates_scope_scheme():
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "query_string": b"",
        "headers": [
            (b"x-forwarded-for", b"198.51.100.9, 10.0.0.3"),
            (b"x-forwarded-proto", b"https"),
        ],
        "client": ("10.0.0.2", 443),
        "server": ("example.test", 443),
    }
    request = ASGIRequest(scope, BytesIO(b""))

    with override_settings(**_settings()):
        TrustedProxyClientIPMiddleware(lambda value: value)(request)

    assert request.META["REMOTE_ADDR"] == "198.51.100.9"
    assert request.scope["scheme"] == "https"
    assert request.scheme == "https"


@pytest.mark.parametrize(
    "peer,forwarded_for,forwarded_proto",
    [
        ("192.0.2.7", "198.51.100.9", "https"),
        ("10.0.0.2", "not-an-ip", "https"),
        ("10.0.0.2", "198.51.100.9, 203.0.113.8, 10.0.0.3", "https"),
    ],
)
def test_untrusted_or_malformed_proxy_headers_are_not_accepted(
    peer, forwarded_for, forwarded_proto
):
    request = RequestFactory().get(
        "/",
        HTTP_X_FORWARDED_FOR=forwarded_for,
        HTTP_X_FORWARDED_PROTO=forwarded_proto,
    )
    request.META["REMOTE_ADDR"] = peer
    original = request.META["REMOTE_ADDR"]

    with override_settings(**_settings()):
        TrustedProxyClientIPMiddleware(lambda value: value)(request)

    assert request.META["REMOTE_ADDR"] == (
        "203.0.113.8" if peer == "10.0.0.2" and "203.0.113.8" in forwarded_for else original
    )
    if peer != "10.0.0.2" or forwarded_for == "not-an-ip":
        assert request.META.get("wsgi.url_scheme") != "https"
