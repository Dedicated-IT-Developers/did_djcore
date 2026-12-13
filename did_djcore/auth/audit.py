import hashlib
import json
import logging
import re

security_logger = logging.getLogger("core.security")
app_logger = logging.getLogger("core.app")
SENSITIVE_FIELDS = {"authorization", "cookie", "password", "secret", "token", "refresh"}
TOKEN_PATH = re.compile(
    r"(?P<prefix>/(?:activate|password-reset-confirm|invitation/set-password)/)"
    r"[^/]+/[^/]+(?P<slash>/?)$",
    re.IGNORECASE,
)


class JSONAuditFormatter(logging.Formatter):
    """Emit a stable, structured audit record without credential material."""

    def format(self, record):
        payload = dict(getattr(record, "audit", {}))
        payload.setdefault("event", record.getMessage())
        payload.setdefault("level", record.levelname.lower())
        return json.dumps(payload, sort_keys=True, default=str)


def client_ip(request) -> str | None:
    if request is None:
        return None
    return request.META.get("REMOTE_ADDR")


def _safe_extra(extra):
    safe = {}
    for key, value in (extra or {}).items():
        normalized = key.lower()
        if any(marker in normalized for marker in SENSITIVE_FIELDS):
            safe[key] = "[REDACTED]"
        elif normalized == "email":
            safe["email_sha256"] = hashlib.sha256(str(value).lower().encode()).hexdigest()
        elif isinstance(value, (str, int, float, bool)) or value is None:
            safe[key] = value
        else:
            safe[key] = str(value)
    return safe


def _safe_path(path):
    if path is None:
        return None
    return TOKEN_PATH.sub(
        r"\g<prefix>[REDACTED]/[REDACTED]\g<slash>",
        str(path),
    )


def audit(event: str, request=None, user=None, *, level="info", extra=None):
    payload = {
        "event": event,
        "ip": client_ip(request),
        "user_id": getattr(user, "pk", None) if user else None,
        "path": _safe_path(getattr(request, "path", None)),
        "method": getattr(request, "method", None),
        "request_id": getattr(request, "headers", {}).get("X-Request-ID") if request else None,
    }
    payload.update(_safe_extra(extra))

    logger = security_logger if any(
        token in event for token in ("login", "register", "password", "activate", "rate", "admin")
    ) else app_logger

    getattr(logger, level.lower(), logger.info)(event, extra={"audit": payload})
