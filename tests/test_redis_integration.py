from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.core.cache import cache
from django.test import override_settings

from did_djcore.auth.rate_limit import _consume


REDIS_URL = os.environ.get("DID_DJCORE_REDIS_URL")
pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        not REDIS_URL,
        reason="Set DID_DJCORE_REDIS_URL to run real Redis integration tests.",
    ),
]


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


def test_real_redis_counts_concurrent_first_bucket_requests():
    with override_settings(**_redis_settings(REDIS_URL)):
        cache.clear()
        with ThreadPoolExecutor(max_workers=16) as pool:
                results = list(
                    pool.map(lambda _: _consume("redis-race", "5/h")[0], range(32))
                )
        assert sum(results) == 5
        cache.clear()


@pytest.mark.parametrize("fail_closed, expected", [(True, False), (False, True)])
def test_real_redis_outage_honors_failure_policy(fail_closed, expected):
    unavailable_url = REDIS_URL.rsplit(":", 1)[0] + ":6399/0"
    with override_settings(
        **_redis_settings(unavailable_url),
        CORE_CONFIG={"CORE": {"RATE_LIMIT_FAIL_CLOSED": fail_closed}},
    ):
        allowed, _ = _consume("redis-outage", "3/m")
        assert allowed is expected
