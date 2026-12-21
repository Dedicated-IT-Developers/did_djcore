from __future__ import annotations

import math
import re
import time
from functools import wraps

from django.core.cache import cache
from django.http import JsonResponse
from django.conf import settings
from django.utils.crypto import salted_hmac

from .audit import rate_event


_RATE_RE = re.compile(r"^\s*([0-9]+)\s*/\s*([0-9]*)([smhd])\s*$")
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
MAX_RATE_COUNT = 2_147_483_647
MAX_RATE_DURATION = 365 * 86400
_RATE_ERROR = "Rate requires a count from 1 to 2147483647 and a duration from 1 second to 365 days (s/m/h/d), for example 5/10m."


def parse_rate(rate: str) -> tuple[int, int]:
    """Parse package rates without echoing potentially sensitive configuration."""
    if not isinstance(rate, str) or len(rate) > 128:
        raise ValueError(_RATE_ERROR)
    match = _RATE_RE.fullmatch(rate)
    if not match:
        raise ValueError(_RATE_ERROR)
    count = int(match[1])
    window = int(match[2] or "1") * _UNITS[match[3]]
    if not 1 <= count <= MAX_RATE_COUNT or not 1 <= window <= MAX_RATE_DURATION:
        raise ValueError(_RATE_ERROR)
    return count, window


def parse_api_rate(rate: str) -> tuple[int, int]:
    """Accept explicit package durations plus DRF's legacy first-letter periods.

    Only package throttle classes use this adapter; third-party DRF classes do not.
    """
    try:
        return parse_rate(rate)
    except ValueError:
        pass
    try:
        if not isinstance(rate, str) or len(rate) > 128:
            raise ValueError
        count, period = rate.split("/")
        # DRF historically interprets sec/min/hour/day (and other suffixes)
        # by their first letter. Keep that behavior for existing API settings.
        window = _UNITS[period[0]]
        count = int(count)
        if not 1 <= count <= MAX_RATE_COUNT:
            raise ValueError
        return count, window
    except (ValueError, KeyError, IndexError):
        raise ValueError(_RATE_ERROR) from None


def window_mode(*, api=False):
    core = getattr(settings, "CORE_CONFIG", {}).get("CORE", {})
    name = "API_RATE_LIMIT_WINDOW_MODE" if api else "RATE_LIMIT_WINDOW_MODE"
    mode = core.get(name, "sliding" if api else "fixed")
    if mode not in (("sliding", "first_attempt") if api else ("fixed", "first_attempt")):
        raise ValueError(f"{name} must select a documented window mode.")
    return mode


# One primary-server EVAL, one key, no WATCH/retry gap or client clock dependency.
# Denied attempts do not extend expiry. Saturation prevents an unbounded counter.
_FIRST_ATTEMPT_SCRIPT = """
local current = redis.call('GET', KEYS[1])
if not current then
    redis.call('SET', KEYS[1], 1, 'PX', ARGV[1])
    return {1, tonumber(ARGV[1])}
end
local ttl = redis.call('PTTL', KEYS[1])
if ttl < 0 then
    return redis.error_reply('Rate window has no expiry')
end
current = tonumber(current)
if not current or current < 1 or current > tonumber(ARGV[2]) + 1 or current % 1 ~= 0 then
    return redis.error_reply('Invalid rate counter')
end
if current <= tonumber(ARGV[2]) then
    current = redis.call('INCR', KEYS[1])
end
return {current, ttl}
"""


def _first_attempt(cache_key, limit, window):
    # Raw integer values deliberately live outside Django's serialized namespace.
    # Import lazily: legacy LocMem/fixed users do not need django-redis installed.
    from django_redis.cache import RedisCache
    from django_redis.client import DefaultClient
    from django.core.cache import caches

    backend = caches["default"]
    if not isinstance(backend, RedisCache):
        raise RuntimeError("First-attempt windows require django-redis.")
    if type(backend.client) is not DefaultClient:
        raise RuntimeError("First-attempt windows require django-redis DefaultClient.")
    client = backend.client.get_client(write=True)
    current, ttl = client.eval(
        _FIRST_ATTEMPT_SCRIPT, 1, backend.make_key(cache_key), window * 1000, limit
    )
    return int(current) <= limit, max(1, math.ceil(int(ttl) / 1000))


def _consume(key: str, rate: str, *, mode=None) -> tuple[bool, int]:
    limit, window = parse_rate(rate)
    mode = window_mode() if mode is None else mode
    if mode not in ("fixed", "first_attempt"):
        raise ValueError("RATE_LIMIT_WINDOW_MODE must be fixed or first_attempt.")
    digest = salted_hmac("did_djcore.rate_limit", str(key), algorithm="sha256").hexdigest()
    try:
        if mode == "first_attempt":
            # Rate changes intentionally establish a fresh budget, without
            # altering existing windows in other workers during rolling deploys.
            result = _first_attempt(f"core-rate:fa:v1:{digest}:{limit}:{window}", limit, window)
            if not result[0]:
                rate_event("rate_limit_denied")
            return result
        now = int(time.time())
        bucket = now // window
        cache_key = f"core-rate:{digest}:{bucket}"
        # Keep 1.1.0 keys/TTL/atomic add+incr for fixed windows.
        if cache.add(cache_key, 1, timeout=window + 1):
            current = 1
        else:
            current = cache.incr(cache_key)
        if current > limit:
            rate_event("rate_limit_denied")
        return current <= limit, max(1, window - now % window)
    except Exception:
        core = getattr(settings, "CORE_CONFIG", {}).get("CORE", {})
        # A production override must not convert a cache outage into admission.
        fail_closed = core.get("ENV") == "prod" or core.get("RATE_LIMIT_FAIL_CLOSED", True)
        rate_event("rate_limit_unavailable", allowed=not fail_closed)
        return (False, window) if fail_closed else (True, 0)


def consume(key: str, rate: str, *, mode=None) -> tuple[bool, int]:
    return _consume(key, rate, mode=mode)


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
