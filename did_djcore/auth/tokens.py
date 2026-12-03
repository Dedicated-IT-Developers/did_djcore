from __future__ import annotations

from django.core import signing
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes, force_str


SALT = "django-project-core.account-activation"


def make_activation_token(user) -> tuple[str, str]:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = signing.dumps(
        {"uid": str(user.pk), "purpose": "activate"},
        salt=SALT,
        compress=True,
    )
    return uid, token


def resolve_activation_token(uidb64: str, token: str, *, max_age: int):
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
        user = user_model.objects.get(pk=uid)
    except user_model.DoesNotExist:
        return None

    if getattr(user, "is_active", False):
        return None

    return user
