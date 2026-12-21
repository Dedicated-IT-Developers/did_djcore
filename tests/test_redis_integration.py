from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.core.cache import cache
from django.test import override_settings

from did_djcore.auth.rate_limit import _consume
from tests.disposable_services import require_disposable_service


REDIS_URL = os.environ.get("DID_DJCORE_REDIS_URL")
pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        not REDIS_URL,
        reason="Set DID_DJCORE_REDIS_URL to run real Redis integration tests.",
    ),
]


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


@pytest.mark.parametrize("rate", ["5/10m", "5/30s"])
def test_real_redis_atomic_first_attempt_concurrency_and_ttl(rate):
    from django.core.cache import caches
    from did_djcore.auth.rate_limit import parse_rate
    with override_settings(**_redis_settings(REDIS_URL)):
        cache.clear()
        try:
            with ThreadPoolExecutor(max_workers=32) as pool:
                results = list(pool.map(lambda _: _consume("first-attempt-race", rate, mode="first_attempt"), range(100)))
            assert sum(allowed for allowed, _ in results) == 5
            window = parse_rate(rate)[1]
            assert all(1 <= retry <= window for _, retry in results)
            backend = caches["default"]
            client = backend.client.get_client(write=True)
            keys = list(client.scan_iter(match=backend.make_key("core-rate:fa:v1:*")))
            assert len(keys) == 1
            ttl_before = client.pttl(keys[0])
            assert 0 < ttl_before <= window * 1000
            assert _consume("first-attempt-race", rate, mode="first_attempt")[0] is False
            assert client.pttl(keys[0]) <= ttl_before
            assert int(client.get(keys[0])) == 6  # saturated, not reset by denials
        finally:
            cache.clear()


def test_real_redis_first_attempt_expiry_and_missing_ttl():
    from django.core.cache import caches
    with override_settings(**_redis_settings(REDIS_URL)):
        cache.clear()
        try:
            assert _consume("expiry", "1/s", mode="first_attempt") == (True, 1)
            assert _consume("expiry", "1/s", mode="first_attempt") == (False, 1)
            time.sleep(1.1)
            assert _consume("expiry", "1/s", mode="first_attempt") == (True, 1)
            backend = caches["default"]
            client = backend.client.get_client(write=True)
            keys = list(client.scan_iter(match=backend.make_key("core-rate:fa:v1:*")))
            assert len(keys) == 1
            client.persist(keys[0])
            assert _consume("expiry", "1/s", mode="first_attempt") == (False, 1)
            assert client.pttl(keys[0]) == -1  # never silently resets corrupted windows
        finally:
            cache.clear()


@pytest.mark.parametrize("fail_closed,expected", [(True, False), (False, True)])
def test_real_redis_first_attempt_outage(fail_closed, expected):
    unavailable = "redis://127.0.0.1:6399/0"
    with override_settings(**_redis_settings(unavailable), CORE_CONFIG={"CORE": {"RATE_LIMIT_FAIL_CLOSED": fail_closed}}):
        assert _consume("outage", "5/10m", mode="first_attempt")[0] is expected


def test_real_redis_first_attempt_across_processes():
    import subprocess
    import sys
    import uuid
    from pathlib import Path

    worker = """
import os
os.environ['DJANGO_SETTINGS_MODULE'] = 'tests.settings'
import django
django.setup()
from django.test import override_settings
from tests.test_redis_integration import _redis_settings
from did_djcore.auth.rate_limit import consume
with override_settings(**_redis_settings(os.environ['DID_DJCORE_REDIS_URL'])):
    print(sum(consume(os.environ['DID_DJCORE_RACE_KEY'], '5/10m', mode='first_attempt')[0] for _ in range(20)))
"""
    environment = {**os.environ, "DID_DJCORE_RACE_KEY": "workers:" + uuid.uuid4().hex}
    with override_settings(**_redis_settings(REDIS_URL)):
        cache.clear()
        try:
            processes = [subprocess.Popen([sys.executable, "-c", worker],
                         cwd=Path(__file__).resolve().parents[1], env=environment,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
            counts = []
            try:
                for process in processes:
                    stdout, stderr = process.communicate(timeout=60)
                    assert process.returncode == 0, "Redis worker failed (output suppressed)"
                    counts.append(int(stdout.strip()))
            finally:
                for process in processes:
                    if process.poll() is None:
                        process.kill()
                        process.communicate()
            assert sum(counts) == 5
        finally:
            cache.clear()


@pytest.mark.parametrize("value", ["invalid", "-1", "0", "1.5"])
def test_real_first_attempt_corrupt_counter_is_not_reset(value):
    from django.core.cache import caches
    with override_settings(**_redis_settings(REDIS_URL)):
        cache.clear()
        try:
            assert _consume("corrupt", "5/10m", mode="first_attempt")[0]
            backend = caches["default"]
            client = backend.client.get_client(write=True)
            key, = client.scan_iter(match=backend.make_key("core-rate:fa:v1:*"))
            client.set(key, value, px=600000)
            assert not _consume("corrupt", "5/10m", mode="first_attempt")[0]
            assert client.get(key).decode() == value
        finally:
            cache.clear()
