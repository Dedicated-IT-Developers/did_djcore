from __future__ import annotations

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.password_validation import validate_password
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.db import transaction, IntegrityError
from django.core.exceptions import ValidationError

from .extensions import apply_registration_fields, password_completed, prepare_password_hooks
from .lifecycle import enabled as lifecycle_enabled, lock_password_user
from hashlib import sha256
from urllib.parse import urlsplit

from .audit import audit, audit_on_commit
from .config import (
    core_config,
    default_role,
    registration_role_field,
    registration_roles_enabled,
    validated_registration_role,
)
from .tokens import (
    make_activation_token,
    make_initial_password_token,
    resolve_activation_token,
    resolve_initial_password_token,
)
from ..models import PendingActivation


def _field_exists(model, name: str) -> bool:
    return any(field.name == name for field in model._meta.get_fields())


def _set_default_role(user):
    role_field = registration_role_field()
    if _field_exists(user.__class__, role_field):
        setattr(user, role_field, default_role())


def _set_registration_role(user, submitted_role=None):
    if not registration_roles_enabled():
        _set_default_role(user)
        return
    role_field = registration_role_field()
    role = validated_registration_role(submitted_role, user.__class__)
    setattr(user, role_field, role)


def _new_user(*, email: str, first_name: str, last_name: str):
    """Construct a user for both email-only and Django's default user model."""
    user_model = get_user_model()
    values = {"email": email, "first_name": first_name.strip(), "last_name": last_name.strip(), "is_active": False}
    if _field_exists(user_model, "username") and user_model.USERNAME_FIELD == "username":
        username_field = user_model._meta.get_field("username")
        username = email
        if len(username) > username_field.max_length:
            digest = sha256(email.encode("utf-8")).hexdigest()[:12]
            username = f"{email[:username_field.max_length - 13]}-{digest}"
        values["username"] = username
    return user_model(**values)


@transaction.atomic
def register_user(
    *, request, email: str, password: str, first_name: str, last_name: str,
    registration_role=None, registration_fields=None,
):
    user_model = get_user_model()
    email = email.strip().lower()

    provisional_user = _new_user(email=email, first_name=first_name, last_name=last_name)
    extension = apply_registration_fields(provisional_user, registration_fields)
    validate_password(password, provisional_user)

    if user_model.objects.filter(email__iexact=email).exists():
        audit("register_duplicate_email", request, extra={"email": email})
        return None

    user = provisional_user
    _set_registration_role(user, registration_role)
    user.set_password(password)
    try:
        with transaction.atomic():
            user.save()
            PendingActivation.objects.create(user=user)
            if extension is not None:
                extension.save_profile(user=user)
    except IntegrityError:
        raise ValidationError("Registration could not be completed.") from None

    uid, token = make_activation_token(user)
    send_activation_email(request, user, uid, token)
    audit_on_commit("register_success", user.pk, using=user._state.db or "default", request=request)
    return user


def authenticate_user(request, email: str, password: str):
    return authenticate(request, email=email.strip().lower(), password=password)


@transaction.atomic
def activate_user(*, request, uidb64: str, token: str):
    from .config import core_config

    max_age = int(core_config("CORE.AUTH_VERIFY_HOURS", 24) * 3600)
    user = resolve_activation_token(uidb64, token, max_age=max_age, for_update=lifecycle_enabled())
    if user is None:
        return None

    user.is_active = True
    user.save(update_fields=["is_active"])
    PendingActivation.objects.filter(user_id=user.pk).delete()
    audit_on_commit("account_activate_success", user.pk, using=user._state.db or "default", request=request)
    return user


def resend_activation(*, request, email: str):
    """Resend only when durable package state says activation is pending."""
    user_model = get_user_model()
    email = email.strip().lower()
    try:
        user = user_model.objects.get(email__iexact=email)
    except user_model.DoesNotExist:
        audit("activation_resend_unknown_email", request, extra={"email": email})
        return None
    if user.is_active:
        audit("activation_resend_active_account", request, user)
        return None
    try:
        pending = PendingActivation.objects.get(user_id=user.pk)
    except PendingActivation.DoesNotExist:
        audit("activation_resend_ineligible_account", request, user)
        return None
    if pending.requires_password_setup:
        return None
    uid, token = make_activation_token(user)
    try:
        send_activation_email(request, user, uid, token)
    except Exception as exc:
        audit(
            "activation_resend_delivery_failure",
            request,
            user,
            level="error",
            extra={"exception_class": exc.__class__.__name__},
        )
        return None
    audit("activation_resend_requested", request, user)
    return user


def request_password_reset(*, request, email: str):
    user_model = get_user_model()
    try:
        user = user_model.objects.get(email__iexact=email.strip())
    except user_model.DoesNotExist:
        audit("password_reset_unknown_email", request, extra={"email": email})
        return None

    if not user.is_active:
        return None

    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    send_password_reset_email(request, user, uid, token)
    audit("password_reset_requested", request, user)
    return user


@transaction.atomic
def confirm_password_reset(*, request, uidb64: str, token: str, password: str):
    user_model = get_user_model()
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        query = user_model.objects.select_for_update() if lifecycle_enabled() else user_model.objects
        user = query.get(pk=uid)
    except (ValueError, TypeError, OverflowError, user_model.DoesNotExist):
        return None

    if lifecycle_enabled() and not user.is_active:
        return None
    if not default_token_generator.check_token(user, token):
        return None

    prepare_password_hooks(user)
    validate_password(password, user)
    user.set_password(password)
    user.save(update_fields=["password"])
    password_completed(user, "reset")
    audit_on_commit("password_reset_completed", user.pk, using=user._state.db or "default", request=request)
    return user


@transaction.atomic
def change_password(*, request, user, password):
    user = lock_password_user(user)
    prepare_password_hooks(user)
    validate_password(password, user)
    user.set_password(password)
    user.save(update_fields=["password"])
    password_completed(user, "change")
    audit_on_commit("password_change_success", user.pk, using=user._state.db or "default", request=request)
    return user


@transaction.atomic
def send_initial_password_setup(*, request, user, api=False):
    """Send a one-time password setup invitation for a consumer-created user.

    The caller must create the user with an unusable password and leave the
    account inactive. This is a trusted application integration point, not a
    public registration endpoint.
    """
    user_model = get_user_model()
    if not getattr(user, "pk", None):
        raise ValueError("The invited user must be saved before sending an invitation.")
    try:
        locked_user = user_model.objects.select_for_update().get(pk=user.pk)
    except user_model.DoesNotExist as exc:
        raise ValueError("The invited user no longer exists.") from exc
    if locked_user.is_active or locked_user.has_usable_password():
        raise ValueError("Initial password setup requires an inactive user with no usable password.")
    if not getattr(locked_user, "email", ""):
        raise ValueError("The invited user must have an email address.")

    pending, _created = PendingActivation.objects.get_or_create(user=locked_user)
    if not pending.requires_password_setup:
        pending.requires_password_setup = True
        pending.save(update_fields=["requires_password_setup", "updated_at"])
    uid, token = make_initial_password_token(locked_user)
    send_initial_password_setup_email(request, locked_user, uid, token, api=api)
    audit("initial_password_setup_invitation_sent", request, locked_user)
    return locked_user


@transaction.atomic
def complete_initial_password_setup(*, request, uidb64: str, token: str, password: str):
    max_age = int(core_config("CORE.AUTH_VERIFY_HOURS", 24) * 3600)
    # Do no database reads before taking the user and invitation row locks.
    # This matters under MySQL's default REPEATABLE READ isolation: ordinary
    # reads made before waiting for a lock could otherwise retain a stale
    # snapshot and allow two requests to consume one invitation.
    user = resolve_initial_password_token(
        uidb64, token, max_age=max_age, for_update=True
    )
    if user is None:
        return None
    try:
        pending = PendingActivation.objects.select_for_update().get(
            user_id=user.pk, requires_password_setup=True
        )
    except PendingActivation.DoesNotExist:
        return None

    prepare_password_hooks(user)
    validate_password(password, user)
    user.set_password(password)
    user.is_active = True
    user.save(update_fields=["password", "is_active"])
    pending.delete()
    password_completed(user, "setup")
    audit_on_commit("initial_password_setup_completed", user.pk, using=user._state.db or "default", request=request)
    return user


def _send_html_email(*, request, user, subject, template, context):
    from django.conf import settings
    html = render_to_string(template, context)
    text = render_to_string(template.replace(".html", ".txt"), context)
    message = EmailMultiAlternatives(
        subject=subject,
        body=text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html, "text/html")
    message.send(fail_silently=False)


def _public_url(path: str) -> str:
    origin = str(core_config("CORE.PUBLIC_ORIGIN", "")).rstrip("/")
    parsed = urlsplit(origin)
    if (
        not origin
        or parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        raise RuntimeError("CORE.PUBLIC_ORIGIN must be a valid absolute origin for email links.")
    if core_config("CORE.ENV") == "prod" and parsed.scheme != "https":
        raise RuntimeError("CORE.PUBLIC_ORIGIN must use https:// in production.")
    return f"{origin}{path}"


def send_activation_email(request, user, uid, token):
    link = _public_url(reverse("core_auth:activate", kwargs={"uidb64": uid, "token": token}))
    _send_html_email(
        request=request,
        user=user,
        subject="Activate your account",
        template="core_auth/email/activation.html",
        context={"user": user, "activation_link": link},
    )


def send_password_reset_email(request, user, uid, token):
    link = _public_url(reverse(
        "core_auth:password_reset_confirm",
        kwargs={"uidb64": uid, "token": token},
    ))
    _send_html_email(
        request=request,
        user=user,
        subject="Reset your password",
        template="core_auth/email/password_reset.html",
        context={"user": user, "reset_link": link},
    )


def send_initial_password_setup_email(request, user, uid, token, *, api=False):
    if api:
        path = reverse("core_api:initial_password_setup", kwargs={"uidb64": uid, "token": token})
    else:
        path = reverse("core_auth:initial_password_setup", kwargs={"uidb64": uid, "token": token})
    link = _public_url(path)
    _send_html_email(
        request=request,
        user=user,
        subject="Set up your account password",
        template="core_auth/email/initial_password_setup.html",
        context={"user": user, "setup_link": link},
    )
