from __future__ import annotations

import os

import pytest
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient


REDIS_URL = os.environ.get("DID_DJCORE_REDIS_URL")
pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        not REDIS_URL,
        reason="Set DID_DJCORE_REDIS_URL to run real Redis authentication tests.",
    ),
]
User = get_user_model()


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


def test_real_redis_identifier_budget_spans_client_ips():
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
                "AUTH_LOGIN_RATE": "120/m",
                "AUTH_LOGIN_IDENTIFIER_RATE": "2/m",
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
