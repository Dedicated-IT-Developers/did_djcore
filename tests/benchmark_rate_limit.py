"""Run with python -m tests.benchmark_rate_limit (no database access).

Set DID_DJCORE_REDIS_URL ONLY to an acknowledged disposable Redis instance.
The optional Redis benchmark uses private per-run keys with 60-second expiry.
"""
import os
import platform
import statistics
import timeit
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tests.settings")
import django  # noqa: E402
django.setup()
from django.test import override_settings  # noqa: E402
from did_djcore.auth.rate_limit import consume, parse_rate, parse_api_rate  # noqa: E402


def measure(name, statement, n):
    samples = timeit.repeat(statement, number=n, repeat=5)
    values = [round(sample * 1e6 / n, 3) for sample in samples]
    print(name, "median_us", statistics.median(values), "samples_us", values)


def main():
    print("Python", platform.python_version(), "Django", django.get_version(), platform.system())
    measure("parse legacy", lambda: parse_rate("10/m"), 100000)
    measure("parse explicit", lambda: parse_rate("5/10m"), 100000)
    measure("parse DRF legacy", lambda: parse_api_rate("10/min"), 100000)
    measure("LocMem fixed consume", lambda: consume("benchmark", "10000000/m"), 10000)
    url = os.getenv("DID_DJCORE_REDIS_URL")
    if not url:
        print("Redis latency NOT MEASURED: DID_DJCORE_REDIS_URL unset")
        return
    with override_settings(CACHES={"default": {
        "BACKEND": "django_redis.cache.RedisCache", "LOCATION": url,
        "OPTIONS": {"IGNORE_EXCEPTIONS": False},
    }}):
        for mode in ("fixed", "first_attempt"):
            key = "benchmark:" + uuid.uuid4().hex
            def operation():
                if not consume(key, "10000000/m", mode=mode)[0]:
                    raise RuntimeError("Redis benchmark denied; measurement invalid")
            operation()  # connect/warm up; any outage aborts the benchmark
            measure("Redis " + mode + " consume", operation, 1000)
            from django.core.cache import caches
            from unittest.mock import patch
            from collections import Counter
            client = caches["default"].client.get_client(write=True)
            commands = Counter()
            original = client.execute_command
            def counted(command, *args, **kwargs):
                commands[str(command)] += 1
                return original(command, *args, **kwargs)
            with patch.object(client, "execute_command", side_effect=counted):
                operation()
            print("Redis", mode, "steady client commands", dict(commands))
            from concurrent.futures import ThreadPoolExecutor
            import time
            started = time.perf_counter()
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda _: operation(), range(100)))
            print("Redis", mode, "8-thread ops/s", round(100 / (time.perf_counter() - started), 2))


if __name__ == "__main__":
    main()
