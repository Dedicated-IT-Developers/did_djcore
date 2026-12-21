from __future__ import annotations

import os

import pytest
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient
from tests.disposable_services import require_disposable_service


REDIS_URL = os.environ.get("DID_DJCORE_REDIS_URL")
pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        not REDIS_URL,
        reason="Set DID_DJCORE_REDIS_URL to run real Redis authentication tests.",
    ),
]
User = get_user_model()


@pytest.fixture(scope="module", autouse=True)
def require_isolated_redis():
    if REDIS_URL:
        require_disposable_service("redis", REDIS_URL)


def _redis_settings(url):
    return {
        "CACHES": {
            "default": {
                "BACKEND": "django_redis.cache.RedisCache",
                "LOCATION": url,
                "OPTIONS": {
                    "CLIENT_CLASS": "django_redis.client.DefaultClient",
                    "IGNORE_EXCEPTIONS": False,
                },
            }
        }
    }


@pytest.mark.parametrize("mode", ["fixed", "first_attempt"])
def test_real_redis_identifier_budget_spans_client_ips(mode):
    user = User.objects.create_user(
        email="redis-shared@example.com",
        password="A-long-test-password-123!",
        is_active=True,
    )
    with override_settings(
        **_redis_settings(REDIS_URL),
        CORE_CONFIG={
            "CORE": {
                "PUBLIC_ORIGIN": "http://testserver",
                "RATE_LIMIT_WINDOW_MODE": mode,
                "API_RATE_LIMIT_WINDOW_MODE": "first_attempt" if mode == "first_attempt" else "sliding",
                "AUTH_LOGIN_RATE": "120/10m",
                "AUTH_LOGIN_IDENTIFIER_RATE": "2/10m",
            }
        },
    ):
        cache.clear()
        responses = [
            APIClient().post(
                "/api/auth/login/",
                {"email": user.email, "password": "wrong-password"},
                format="json",
                REMOTE_ADDR=f"198.51.100.{60 + index}",
            )
            for index in range(3)
        ]
        cache.clear()

    assert [response.status_code for response in responses[:2]] == [401, 401]
    assert responses[2].status_code == 429
    assert responses[2]["Retry-After"]


@pytest.mark.parametrize("api", [False, True])
def test_real_first_attempt_shared_ip_and_transport(api):
    from django.test import Client
    password = "A-long-test-password-123!"
    users = [User.objects.create_user(email=f"first-window-{i}@example.com", password=password, is_active=True) for i in range(3)]
    core = {"PUBLIC_ORIGIN": "http://testserver", "RATE_LIMIT_WINDOW_MODE": "first_attempt",
            "API_RATE_LIMIT_WINDOW_MODE": "first_attempt", "AUTH_LOGIN_RATE": "2/10m",
            "AUTH_LOGIN_IDENTIFIER_RATE": "1/10m"}
    with override_settings(**_redis_settings(REDIS_URL), CORE_CONFIG={"CORE": core}):
        cache.clear()
        try:
            client = APIClient() if api else Client()
            path = "/api/auth/login/" if api else "/auth/login/"
            responses = [client.post(path, {"email": user.email, "password": password}, REMOTE_ADDR="198.51.100.90") for user in users]
            assert [response.status_code for response in responses] == ([200, 200, 429] if api else [302, 302, 429])
            assert 1 <= int(responses[-1]["Retry-After"]) <= 600
            if api:
                client.credentials(HTTP_AUTHORIZATION="Bearer " + responses[0].data["access"])
                assert client.get("/api/auth/profile/").status_code == 200
        finally:
            cache.clear()


@pytest.mark.parametrize("api", [False, True])
def test_real_first_attempt_registration(api):
    from django.test import Client
    core = {"PUBLIC_ORIGIN": "http://testserver", "RATE_LIMIT_WINDOW_MODE": "first_attempt",
            "API_RATE_LIMIT_WINDOW_MODE": "first_attempt", "AUTH_REGISTER_RATE": "1/10m"}
    with override_settings(**_redis_settings(REDIS_URL), CORE_CONFIG={"CORE": core}):
        cache.clear()
        try:
            client = APIClient() if api else Client()
            path = "/api/auth/register/" if api else "/auth/register/"
            payload = {"email": "window-register@example.com", "first_name": "Window", "last_name": "User",
                       "password": "A-long-test-password-123!"}
            if not api:
                payload["password1"] = payload["password"]
                payload["password2"] = payload["password"]
            first = client.post(path, payload)
            assert first.status_code == (201 if api else 302)
            payload["email"] = "window-register-two@example.com"
            second = client.post(path, payload)
            assert second.status_code == 429
            assert not User.objects.filter(email=payload["email"]).exists()
        finally:
            cache.clear()
