from __future__ import annotations

from django.core import signing
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes, force_str


def _credential_state(user):
    from .lifecycle import enabled
    return {"credential_version": user.get_session_auth_hash()} if enabled() else {}


def _current_credential(user, payload):
    from .lifecycle import enabled
    from django.utils.crypto import constant_time_compare
    return not enabled() or constant_time_compare(payload.get("credential_version", ""), user.get_session_auth_hash())


SALT = "django-project-core.account-activation"


def make_activation_token(user) -> tuple[str, str]:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = signing.dumps(
        {"uid": str(user.pk), "purpose": "activate", **_credential_state(user)},
        salt=SALT,
        compress=True,
    )
    return uid, token


def resolve_activation_token(uidb64: str, token: str, *, max_age: int, for_update=False):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        payload = signing.loads(token, salt=SALT, max_age=max_age)
    except (ValueError, signing.BadSignature, signing.SignatureExpired, TypeError):
        return None

    if payload.get("purpose") != "activate" or str(payload.get("uid")) != uid:
        return None

    from django.contrib.auth import get_user_model
    user_model = get_user_model()
    try:
        query = user_model.objects.select_for_update() if for_update else user_model.objects
        user = query.get(pk=uid)
    except user_model.DoesNotExist:
        return None

    if not _current_credential(user, payload):
        return None
    if getattr(user, "is_active", False):
        return None

    from ..models import PendingActivation
    if not PendingActivation.objects.filter(
        user_id=user.pk, requires_password_setup=False
    ).exists():
        return None

    return user


def make_initial_password_token(user) -> tuple[str, str]:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = signing.dumps(
        {"uid": str(user.pk), "purpose": "initial-password", **_credential_state(user)},
        salt=SALT,
        compress=True,
    )
    return uid, token


def resolve_initial_password_token(
    uidb64: str, token: str, *, max_age: int, for_update: bool = False
):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        payload = signing.loads(token, salt=SALT, max_age=max_age)
    except (ValueError, signing.BadSignature, signing.SignatureExpired, TypeError):
        return None

    if payload.get("purpose") != "initial-password" or str(payload.get("uid")) != uid:
        return None

    from django.contrib.auth import get_user_model
    from ..models import PendingActivation

    user_model = get_user_model()
    user_query = user_model.objects
    if for_update:
        user_query = user_query.select_for_update()
    try:
        user = user_query.get(pk=uid)
    except user_model.DoesNotExist:
        return None

    if not _current_credential(user, payload):
        return None
    if user.is_active or user.has_usable_password():
        return None
    pending_query = PendingActivation.objects.filter(
        user_id=user.pk, requires_password_setup=True
    )
    if for_update:
        pending_query = pending_query.select_for_update()
    if pending_query.first() is None:
        return None
    return user
