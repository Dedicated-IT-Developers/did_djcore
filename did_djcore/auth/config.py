from __future__ import annotations

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import FieldDoesNotExist, ImproperlyConfigured


def core_config(path: str, default=None):
    current = getattr(settings, "CORE_CONFIG", {})
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return default
        current = current[part]
    return current


def role_redirects() -> dict[str, str]:
    return dict(core_config("CORE.AUTH_ROLE_REDIRECTS", {}))


def role_of(user) -> str | None:
    field = core_config("CORE.AUTH_ROLE_FIELD", "role")
    return getattr(user, field, None)


def default_role() -> str:
    return str(core_config("CORE.AUTH_DEFAULT_ROLE", "user"))


def registration_roles_enabled() -> bool:
    return bool(core_config("CORE.ALLOW_ROLE_ON_REGISTRATION", False))


def registration_role_field() -> str:
    return str(core_config("CORE.AUTH_ROLE_FIELD", "role"))


def registration_role_choices(model=None) -> list[tuple[object, str]]:
    """Return the configured allow-list in its declared order with model labels."""
    if not registration_roles_enabled():
        return []

    model = model or get_user_model()
    field_name = registration_role_field()
    try:
        field = model._meta.get_field(field_name)
    except FieldDoesNotExist as exc:
        raise ImproperlyConfigured(
            f"ALLOW_ROLE_ON_REGISTRATION requires AUTH_ROLE_FIELD {field_name!r} "
            f"to exist on {model._meta.label}."
        ) from exc

    model_choices = list(field.flatchoices)
    if not model_choices:
        raise ImproperlyConfigured(
            f"ALLOW_ROLE_ON_REGISTRATION requires {model._meta.label}.{field_name} "
            "to define concrete choices."
        )

    configured = list(core_config("CORE.ROLES_ON_REGISTRATION", []))
    if not configured:
        raise ImproperlyConfigured(
            "ALLOW_ROLE_ON_REGISTRATION requires a non-empty ROLES_ON_REGISTRATION allow-list."
        )

    choices_by_text = {str(value): (value, str(label)) for value, label in model_choices}
    unknown = [value for value in configured if str(value) not in choices_by_text]
    if unknown:
        joined = ", ".join(repr(value) for value in unknown)
        raise ImproperlyConfigured(
            f"ROLES_ON_REGISTRATION contains values not defined by "
            f"{model._meta.label}.{field_name}: {joined}."
        )
    result = []
    seen = set()
    for value in configured:
        key = str(value)
        if key not in seen:
            result.append(choices_by_text[key])
            seen.add(key)
    return result


def validated_registration_role(value, model=None):
    """Authorize one submitted role and return its model-native choice value."""
    choices = registration_role_choices(model)
    allowed = {str(choice_value): choice_value for choice_value, _label in choices}
    if value is None or str(value) not in allowed:
        raise ValueError("Select a valid registration role.")
    return allowed[str(value)]
