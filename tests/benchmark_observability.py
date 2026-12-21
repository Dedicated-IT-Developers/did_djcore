"""Local microbenchmarks only; no service connections or production claims."""
import json
import logging
import os
import platform
import statistics
import timeit

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tests.settings")
import django  # noqa: E402

django.setup()
from django.http import HttpResponse  # noqa: E402
from django.test import RequestFactory  # noqa: E402
from did_djcore.auth.audit import JSONAuditFormatter  # noqa: E402
from did_djcore.observability import RequestIDMiddleware  # noqa: E402


def main():
    request = RequestFactory().get("/")
    baseline = lambda: HttpResponse()  # noqa: E731
    middleware = RequestIDMiddleware(lambda request: HttpResponse())
    record = logging.makeLogRecord({"msg": "login_success", "audit": {
        "event": "login_success", "user_id": 1, "path": "/auth/login/", "request_id": None,
    }})
    formatter = JSONAuditFormatter()
    samples = {
        "response_only_us": lambda: baseline(),
        "response_with_request_id_us": lambda: middleware(request),
        "json_audit_format_us": lambda: formatter.format(record),
    }
    result = {"python": platform.python_version(), "django": django.get_version(), "platform": platform.platform(),
              "iterations": 10000, "repetitions": 5, "median_microseconds": {}}
    for name, action in samples.items():
        result["median_microseconds"][name] = round(statistics.median(timeit.repeat(action, repeat=5, number=10000)) * 100, 3)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
