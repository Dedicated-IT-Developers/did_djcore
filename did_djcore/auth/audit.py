import hashlib
import json
import logging
import re

security_logger = logging.getLogger("core.security")
app_logger = logging.getLogger("core.app")
SENSITIVE_FIELDS = {"authorization", "cookie", "password", "secret", "token", "refresh", "credential", "body", "session", "api_key", "headers"}
TOKEN_PATH = re.compile(
    r"(?P<prefix>/(?:activate|password-reset-confirm|invitation/set-password)/)"
    r"[^/]+/[^/]+(?P<slash>/?)$",
    re.IGNORECASE,
)


class JSONAuditFormatter(logging.Formatter):
    """Emit a stable, structured audit record without credential material."""

    def format(self, record):
        payload = _safe_extra(getattr(record, "audit", {}))
        payload["event"] = _event_name(payload.get("event"))
        from ..observability import request_id_context
        payload["request_id"] = payload.get("request_id") or request_id_context.get()
        payload.setdefault("level", record.levelname.lower())
        return json.dumps(payload, sort_keys=True, default=str)


def client_ip(request) -> str | None:
    if request is None:
        return None
    return request.META.get("REMOTE_ADDR")


def _safe_extra(extra, depth=0):
    if extra is None:
        return {}
    if not isinstance(extra, dict) or depth > 5:
        return {"detail": "[REDACTED]"}
    safe = {}
    for key, value in list(extra.items())[:100]:
        if not isinstance(key, str):
            continue
        normalized = key.lower()
        if any(marker in normalized for marker in SENSITIVE_FIELDS):
            safe[key] = "[REDACTED]"
        elif normalized == "email":
            safe["email_sha256"] = hashlib.sha256(value.lower().encode()).hexdigest() if isinstance(value, str) else "[REDACTED]"
        elif normalized == "path":
            safe[key] = _safe_path(value)
        elif normalized == "request_id":
            from ..observability import valid_request_id
            safe[key] = valid_request_id(value)
        elif isinstance(value, dict):
            safe[key] = _safe_extra(value, depth + 1)
        elif isinstance(value, (str, int, float, bool)) or value is None:
            safe[key] = value
        else:
            safe[key] = "[REDACTED]"
    return safe


def _safe_path(path):
    if not isinstance(path, str):
        return None
    return TOKEN_PATH.sub(
        r"\g<prefix>[REDACTED]/[REDACTED]\g<slash>",
        path.split("?", 1)[0].split("#", 1)[0],
    )


def _event_name(value):
    return value if isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_.-]{0,99}", value) else "application_log"


def audit(event: str, request=None, user=None, *, level="info", extra=None):
    from ..observability import request_id_context
    event = _event_name(event)
    payload = {
        "event": event,
        "ip": client_ip(request),
        "user_id": getattr(user, "pk", None) if user else None,
        "path": _safe_path(getattr(request, "path", None)),
        "method": getattr(request, "method", None),
        "request_id": getattr(request, "request_id", None) if request else request_id_context.get(),
    }
    payload.update(_safe_extra(extra))
    payload["event"] = event
    payload = _safe_extra(payload)

    logger = security_logger if any(
        token in event for token in ("login", "register", "password", "activate", "rate", "admin", "account", "api_key", "role")
    ) else app_logger

    try:
        getattr(logger, level.lower(), logger.info)(event, extra={"audit": payload})
    except Exception:
        # Logging must not turn successful auth into a rollback or leak exceptions.
        # Best effort; operators must monitor the sink independently.
        pass


def audit_on_commit(event, user_id, *, using="default", request=None):
    from django.db import transaction
    from types import SimpleNamespace
    from ..observability import request_id_context
    correlation = getattr(request, "request_id", None) or request_id_context.get()
    # Snapshot only permitted scalar context, never retain the request/body/user.
    snapshot = None if request is None else SimpleNamespace(
        META={"REMOTE_ADDR": client_ip(request)}, path=_safe_path(request.path),
        method=request.method, request_id=correlation,
    )
    transaction.on_commit(lambda: audit(event, request=snapshot, user=SimpleNamespace(pk=user_id),
                                       extra={"request_id": correlation}), using=using)


def rate_event(event, *, allowed=False):
    """Opt-in outcomes only: never copy identities, keys or exception details."""
    from django.conf import settings
    if getattr(settings, "CORE_RATE_LIMIT_LOG_EVENTS", False):
        audit(event, level="warning", extra={"allowed": allowed})
