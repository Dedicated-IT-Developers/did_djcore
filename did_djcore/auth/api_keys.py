from __future__ import annotations

import hashlib
import hmac
import secrets
import re
from datetime import datetime

from django.db import transaction
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission

from ..models import APIKey


_KEY_PART = re.compile(r"^[A-Za-z0-9_-]{12,64}$")
_GENERIC_FAILURE = "Invalid API key credentials."


def _valid_scopes(scopes) -> list[str]:
    if isinstance(scopes, str):
        scopes = [scopes]
    if not isinstance(scopes, (list, tuple, set)):
        raise ValueError("API key scopes must be an iterable of strings.")
    result = []
    for scope in scopes:
        if not isinstance(scope, str) or not scope or len(scope) > 100 or any(ch.isspace() for ch in scope):
            raise ValueError("API key scopes must be non-empty strings without whitespace.")
        if scope not in result:
            result.append(scope)
    return result


@transaction.atomic
def create_api_key(*, user, name: str, scopes=(), expires_at: datetime | None = None) -> tuple[APIKey, str]:
    """Create a key and return its one-time plaintext credential with the row."""
    if not getattr(user, "is_authenticated", False) or not getattr(user, "pk", None):
        raise ValueError("API keys must belong to a saved authenticated user.")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        raise ValueError("API key name must contain 1 to 100 characters.")
    if expires_at is not None and (timezone.is_naive(expires_at) or expires_at <= timezone.now()):
        raise ValueError("API key expiration must be a future timezone-aware datetime.")

    from .lifecycle import enabled, restricted, _guard
    if enabled():
        _guard(user)
        user = type(user).objects.select_for_update().get(pk=user.pk)
        if not user.is_active or restricted(user):
            raise ValueError("Account is not eligible for API keys.")
    identifier = secrets.token_urlsafe(12)
    secret = secrets.token_urlsafe(32)
    key = APIKey.objects.create(
        user=user,
        name=name.strip(),
        identifier=identifier,
        secret_hash=hashlib.sha256(secret.encode("ascii")).hexdigest(),
        scopes=_valid_scopes(scopes),
        expires_at=expires_at,
    )
    from .audit import audit_on_commit
    audit_on_commit("api_key_created", user.pk, using=key._state.db or "default")
    return key, f"ck_live_{identifier}.{secret}"


@transaction.atomic
def rotate_api_key(api_key: APIKey, *, name: str | None = None, expires_at: datetime | None = None) -> tuple[APIKey, str]:
    """Revoke an existing key and issue a replacement with the same owner/scopes."""
    from .lifecycle import enabled, _guard
    if enabled():
        _guard(api_key.user)
        type(api_key.user).objects.select_for_update().get(pk=api_key.user_id)
    current = APIKey.objects.select_for_update().get(pk=api_key.pk)
    if not current.is_active:
        raise ValueError("Only an active API key can be rotated.")
    scopes = list(current.scopes)
    owner = current.user
    selected_name = name or current.name
    current.revoke()
    return create_api_key(
        user=owner,
        name=selected_name,
        scopes=scopes,
        expires_at=expires_at if expires_at is not None else current.expires_at,
    )


class APIKeyAuthentication(BaseAuthentication):
    """Authenticate Authorization: ApiKey ck_live_<identifier>.<secret>."""

    keyword = b"apikey"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != self.keyword:
            return None
        if len(parts) != 2:
            raise AuthenticationFailed(_GENERIC_FAILURE)
        try:
            credential = parts[1].decode("ascii")
        except UnicodeDecodeError as exc:
            raise AuthenticationFailed(_GENERIC_FAILURE) from exc
        if not credential.startswith("ck_live_") or credential.count(".") != 1:
            raise AuthenticationFailed(_GENERIC_FAILURE)
        identifier, secret = credential[len("ck_live_"):].split(".", 1)
        if not _KEY_PART.fullmatch(identifier) or not _KEY_PART.fullmatch(secret):
            raise AuthenticationFailed(_GENERIC_FAILURE)
        try:
            key = APIKey.objects.select_related("user").get(identifier=identifier, revoked_at__isnull=True)
        except APIKey.DoesNotExist as exc:
            raise AuthenticationFailed(_GENERIC_FAILURE) from exc
        candidate_hash = hashlib.sha256(secret.encode("ascii")).hexdigest()
        if not hmac.compare_digest(candidate_hash, key.secret_hash) or not key.is_active:
            raise AuthenticationFailed(_GENERIC_FAILURE)
        if not getattr(key.user, "is_active", True):
            raise AuthenticationFailed(_GENERIC_FAILURE)
        from .lifecycle import restricted
        if restricted(key.user):
            raise AuthenticationFailed(_GENERIC_FAILURE)
        now = timezone.now()
        APIKey.objects.filter(pk=key.pk).update(last_used_at=now)
        key.last_used_at = now
        return key.user, key

    def authenticate_header(self, request):
        return "ApiKey"


class APIKeyScopePermission(BasePermission):
    """Require explicit scopes on each endpoint that accepts an API key."""

    message = "This endpoint is not enabled for API key access or the key lacks a required scope."

    def has_permission(self, request, view):
        key = getattr(request, "auth", None)
        if not getattr(key, "is_api_key", False):
            return True
        required = getattr(view, "api_key_scopes", None)
        if isinstance(required, str):
            required = (required,)
        if not required:
            return False
        return set(required).issubset(set(key.scopes))
