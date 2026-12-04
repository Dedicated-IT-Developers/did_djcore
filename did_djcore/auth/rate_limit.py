from __future__ import annotations

import re
import time
from functools import wraps

from django.core.cache import cache
from django.http import JsonResponse
from django.conf import settings
from django.utils.crypto import salted_hmac


_RATE_RE = re.compile(r"^\s*(\d+)\s*/\s*([smhd])\s*$")
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def parse_rate(rate: str) -> tuple[int, int]:
    match = _RATE_RE.match(rate)
    if not match:
        raise ValueError(f"Invalid rate {rate!r}; expected formats such as '10/m'.")
    count = int(match.group(1))
    window = _UNITS[match.group(2)]
    if count < 1:
        raise ValueError("Rate count must be at least 1.")
    return count, window


def _consume(key: str, rate: str) -> tuple[bool, int]:
    limit, window = parse_rate(rate)
    bucket = int(time.time() // window)
    digest = salted_hmac("did_djcore.rate_limit", str(key), algorithm="sha256").hexdigest()
    cache_key = f"core-rate:{digest}:{bucket}"

    try:
        # Cache ``add`` and ``incr`` are atomic operations for the required
        # production Redis backend. A caller that loses initialization must
        # increment, never reread the initial value, or concurrent callers can
        # all be admitted for the same fresh bucket.
        if cache.add(cache_key, 1, timeout=window + 1):
            current = 1
        else:
            current = cache.incr(cache_key)
        return current <= limit, max(0, window - (int(time.time()) % window))
    except Exception:
        fail_closed = getattr(settings, "CORE_CONFIG", {}).get("CORE", {}).get(
            "RATE_LIMIT_FAIL_CLOSED", True
        )
        if fail_closed:
            return False, window
        return True, 0


def consume(key: str, rate: str) -> tuple[bool, int]:
    return _consume(key, rate)


def rate_limit(
    key_func,
    rate: str | callable,
    *,
    json=False,
    methods=None,
):
    limited_methods = (
        {str(method).upper() for method in methods}
        if methods is not None
        else None
    )

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            # Do not count request methods that are not configured.
            if (
                limited_methods is not None
                and request.method.upper() not in limited_methods
            ):
                return view(request, *args, **kwargs)

            configured_rate = (
                rate(request)
                if callable(rate)
                else rate
            )

            key = key_func(request)
            allowed, retry_after = _consume(
                f"{view.__module__}.{view.__name__}:{key}",
                configured_rate,
            )

            if allowed:
                return view(request, *args, **kwargs)

            if json or request.path.startswith("/api/"):
                response = JsonResponse(
                    {
                        "error": "rate_limited",
                        "detail": "Too many requests.",
                    },
                    status=429,
                )
            else:
                from django.shortcuts import render

                response = render(
                    request,
                    "core_auth/errors/429.html",
                    status=429,
                    context={
                        "retry_after": retry_after,
                    },
                )

            response["Retry-After"] = str(retry_after)
            return response

        return wrapped

    return decorator


def ip_key(request) -> str:
    return f"ip:{request.META.get('REMOTE_ADDR', 'unknown')}"


def email_key(field="email"):
    def key(request):
        value = request.POST.get(field) or request.GET.get(field) or ""
        return f"email:{value.strip().casefold()[:254]}"
    return key
