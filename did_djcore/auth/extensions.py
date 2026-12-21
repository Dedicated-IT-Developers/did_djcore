"""Opt-in authentication extension contracts. No credentials enter hook events."""
from dataclasses import dataclass
import logging
from uuid import uuid4

from django import forms
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import transaction, router
from django.utils.module_loading import import_string

from .config import registration_role_field


def _resolve(value):
    return import_string(value) if isinstance(value, str) else value


class RegistrationFields(forms.Form):
    """Declare extra fields; explicitly allow scalar user assignments in user_fields."""
    user_fields = ()

    def __init__(self, *args, email=None, **kwargs):
        self.email = email
        super().__init__(*args, **kwargs)

    def save_profile(self, *, user):
        """Create related consumer records in the registration transaction."""


def registration_form(data=None, *, email=None, prefix=None):
    configured = getattr(settings, "CORE_REGISTRATION_FORM", None)
    if configured is None:
        return None
    cls = _resolve(configured)
    if not isinstance(cls, type) or not issubclass(cls, RegistrationFields):
        raise ImproperlyConfigured("CORE_REGISTRATION_FORM must subclass RegistrationFields.")
    form = cls(data=data, email=email, prefix=prefix)
    protected = {"password", "password1", "password2", "email", "is_staff", "is_superuser",
                 "is_active", "groups", "user_permissions", "last_login", "pk", "id",
                 "role", "tenant", "tenant_id", registration_role_field(),
                 getattr(settings, "CORE_PASSWORD_CHANGE_FIELD", "")}
    if protected.intersection(form.fields) or not set(form.user_fields) <= set(form.fields):
        raise ImproperlyConfigured("Registration extension fields must not include protected fields; user_fields must be declared fields.")
    return form


def apply_registration_fields(user, data):
    data = {} if data is None else data
    if not isinstance(data, dict):
        raise ValidationError("Registration fields must be an object.")
    form = registration_form(data=data, email=user.email)
    if form is None:
        if data:
            raise ValidationError("Registration extensions are not enabled.")
        return None
    require_default_database(user)
    if set(data) - set(form.fields):
        raise ValidationError("Unsupported registration fields.")
    if not form.is_valid():
        # Consumer validators may include submitted values; never echo their messages.
        raise ValidationError("Additional registration fields are invalid.")
    for name in form.user_fields:
        field = user._meta.get_field(name)
        if field.is_relation or field.primary_key or not field.editable:
            raise ImproperlyConfigured("Registration user_fields must be editable scalar fields.")
        setattr(user, name, field.clean(form.cleaned_data[name], user))
    return form


@dataclass(frozen=True)
class PasswordCompletion:
    event_id: str
    user_id: object
    operation: str
    database: str


def require_default_database(user):
    """Opt-in extension transactions currently support the default database only."""
    from ..models import PendingActivation
    if (user._state.db not in (None, "default") or
            router.db_for_write(type(user), instance=user) != "default" or
            router.db_for_write(PendingActivation, instance=user) != "default"):
        raise ImproperlyConfigured("Authentication extensions require user and pending activation writes on the default database.")


def password_hook_callbacks(name):
    configured = getattr(settings, name, ())
    if not isinstance(configured, (list, tuple)):
        raise ImproperlyConfigured("Password hook settings must be ordered lists or tuples.")
    callbacks = [_resolve(item) for item in configured]
    if not all(callable(callback) for callback in callbacks):
        raise ImproperlyConfigured("Password hooks must resolve to callables.")
    return callbacks


def prepare_password_hooks(user):
    if getattr(settings, "CORE_PASSWORD_TRANSACTION_HOOKS", ()) or getattr(settings, "CORE_PASSWORD_COMMIT_HOOKS", ()):
        require_default_database(user)


def password_completed(user, operation):
    """Run ordered transactional handlers, then schedule best-effort notifications."""
    event = PasswordCompletion(str(uuid4()), user.pk, operation, user._state.db or "default")
    try:
        transactional = password_hook_callbacks("CORE_PASSWORD_TRANSACTION_HOOKS")
        notifications = password_hook_callbacks("CORE_PASSWORD_COMMIT_HOOKS")
        for callback in transactional:
            callback(event)
    except Exception:
        raise ValidationError("Password completion handler failed; no password change was committed.") from None

    def notify():
        for callback in notifications:
            try:
                callback(event)
            except Exception:
                # Do not log callback messages/tracebacks: they may contain secrets.
                try:
                    logging.getLogger("core.security").error("password_completion_notification_failed")
                except Exception:
                    # A failing consumer logging handler must not fail committed auth.
                    pass
    transaction.on_commit(notify, using=event.database)


def login_mode():
    mode = getattr(settings, "CORE_AUTH_LOGIN_MODE", "email")
    if mode not in {"email", "email_or_username"}:
        raise ImproperlyConfigured("CORE_AUTH_LOGIN_MODE must be email or email_or_username.")
    if mode == "email_or_username" and list(settings.AUTHENTICATION_BACKENDS) != ["did_djcore.auth.backends.EmailBackend"]:
        raise ImproperlyConfigured("Identifier mode requires the package EmailBackend alone.")
    return mode
