"""Optional correlation and logging configuration; no dependency probes."""
from contextvars import ContextVar
import ipaddress
import logging
import re
from pathlib import Path
from uuid import uuid4

from asgiref.sync import iscoroutinefunction
from django.conf import settings
from django.utils.decorators import sync_and_async_middleware

request_id_context = ContextVar("core_request_id", default=None)
_ID = re.compile(r"[a-f0-9]{32}\Z")


def valid_request_id(value):
    return value if isinstance(value, str) and _ID.fullmatch(value) else None


def _select_id(request):
    core = getattr(settings, "CORE_CONFIG", {}).get("CORE", {})
    # This middleware runs BEFORE proxy normalization: inspect the socket peer.
    if core.get("TRUST_PROXY"):
        try:
            peer = ipaddress.ip_address(request.META.get("REMOTE_ADDR", ""))
            trusted = any(peer in ipaddress.ip_network(cidr) for cidr in core.get("TRUSTED_PROXY_CIDRS", []))
        except ValueError:
            trusted = False
        if trusted:
            supplied = valid_request_id(request.headers.get("X-Request-ID"))
            if supplied:
                return supplied
    return uuid4().hex


@sync_and_async_middleware
def RequestIDMiddleware(get_response):
    if iscoroutinefunction(get_response):
        async def middleware(request):
            request.request_id = _select_id(request)
            token = request_id_context.set(request.request_id)
            try:
                response = await get_response(request)
                response["X-Request-ID"] = request.request_id
                return response
            finally:
                request_id_context.reset(token)
    else:
        def middleware(request):
            request.request_id = _select_id(request)
            token = request_id_context.set(request.request_id)
            try:
                response = get_response(request)
                response["X-Request-ID"] = request.request_id
                return response
            finally:
                request_id_context.reset(token)
    return middleware


class CorrelationFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id_context.get()
        return True


def configure_logging(config, base_dir):
    from .config.env import env, env_bool, env_int
    mode = env("CORE_LOG_FORMAT", "text")
    if mode not in ("text", "json"):
        raise ValueError("CORE_LOG_FORMAT must be text or json.")
    correlation = env_bool("CORE_REQUEST_ID_ENABLED", False)
    if mode == "json":
        config["handlers"]["console"]["formatter"] = "security"
    if correlation:
        config["filters"] = {"correlation": {"()": "did_djcore.observability.CorrelationFilter"}}
        for handler in config["handlers"].values():
            handler["filters"] = ["correlation"]
        config["formatters"]["default"]["format"] += " [request_id={request_id}]"
    path = env("CORE_LOG_FILE", "")
    if path:
        maximum = env_int("CORE_LOG_MAX_BYTES", 10485760)
        backups = env_int("CORE_LOG_BACKUP_COUNT", 5)
        if not 1024 <= maximum <= 1073741824 or not 1 <= backups <= 100:
            raise ValueError("File logging requires CORE_LOG_MAX_BYTES=1024..1073741824 and CORE_LOG_BACKUP_COUNT=1..100.")
        try:
            destination = Path(path)
            if not destination.is_absolute() or '..' in destination.parts:
                raise ValueError
            destination = destination.resolve()
            if not destination.parent.is_dir() or destination.is_dir():
                raise ValueError
            for public in (Path(base_dir) / "media", Path(base_dir) / "staticfiles"):
                if destination.is_relative_to(public.resolve()):
                    raise ValueError
            if destination.suffix.lower() != '.log':
                raise ValueError
        except (ValueError, OSError):
            raise ValueError("CORE_LOG_FILE requires an absolute .log path in an existing private directory, outside media/staticfiles.") from None
        config["handlers"]["rotating_file"] = {
            "class": "logging.handlers.RotatingFileHandler", "filename": str(destination),
            "maxBytes": maximum, "backupCount": backups, "encoding": "utf-8",
            "delay": True, "formatter": "security",
            **({"filters": ["correlation"]} if correlation else {}),
        }
        for name in ("core.app", "core.security"):
            config["loggers"][name]["handlers"].append("rotating_file")
    return config
