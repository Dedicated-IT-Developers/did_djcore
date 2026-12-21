"""Opt-in, default-database account lifecycle services."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import transaction, router
from django.http import JsonResponse
from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin

from .extensions import require_default_database


def enabled():
    return getattr(settings, "CORE_ACCOUNT_LIFECYCLE_ENABLED", False)


def restriction_field():
    from django.db.models import BooleanField
    name = getattr(settings, "CORE_PASSWORD_CHANGE_FIELD", "")
    if name:
        try:
            field = get_user_model()._meta.get_field(name)
            if name in {"is_staff", "is_superuser", "is_active"} or not isinstance(field, BooleanField) or field.null:
                raise ValueError
        except Exception:
            raise ImproperlyConfigured("Lifecycle requires a dedicated non-null Boolean user field.") from None
    return name


def restricted(user):
    if not enabled() or not getattr(user, "is_authenticated", False):
        return False
    field = restriction_field()
    if not field:
        return False
    value = getattr(user, field, None)
    if not isinstance(value, bool):
        raise ImproperlyConfigured("CORE_PASSWORD_CHANGE_FIELD must identify a Boolean field.")
    return value


def recovery_allowed(request):
    match = getattr(request, "resolver_match", None)
    name = getattr(match, "view_name", "")
    return request.method in ("GET", "POST", "HEAD", "OPTIONS") and name in {
        "core_auth:change_password", "core_auth:logout",
        "core_auth:password_reset_request", "core_auth:password_reset_confirm",
        "core_api:change_password", "core_api:logout",
        "core_api:password_reset", "core_api:password_reset_confirm",
    }


class PasswordLifecycleMiddleware(MiddlewareMixin):
    """Deny restricted sessions, including admin and custom direct URLs."""
    def process_view(self, request, view_func, view_args, view_kwargs):
        if restricted(getattr(request, "user", None)) and not recovery_allowed(request):
            return JsonResponse({"error": "password_change_required"}, status=403)
        return None


def clear_password_restriction(event):
    """Transactional PasswordCompletion callback; never register post-commit."""
    if not enabled():
        return
    field = restriction_field()
    if field:
        get_user_model().objects.using(event.database).filter(pk=event.user_id).update(**{field: False})


def lock_password_user(user):
    """Reject stale authenticated password operations following revocation/change."""
    if not enabled():
        return user
    require_default_database(user)
    current = type(user).objects.select_for_update().get(pk=user.pk)
    if not current.is_active or current.password != user.password:
        raise ValidationError("Account credentials changed; authenticate again.")
    return current


def _guard(user):
    if not enabled():
        raise ImproperlyConfigured("Enable CORE_ACCOUNT_LIFECYCLE_ENABLED before lifecycle operations.")
    require_default_database(user)
    from ..models import APIKey
    if router.db_for_write(APIKey, instance=user) != "default":
        raise ImproperlyConfigured("Lifecycle requires API key writes on the default database.")


@transaction.atomic
def revoke_credentials(*, user, deactivate=False):
    """Invalidate password, sessions, password-aware JWTs, keys and invitations.

    Trusted server-side API; caller MUST authorize the operator. New password
    recovery is required. Returns a refreshed locked user, not a credential.
    """
    _guard(user)
    from ..models import APIKey, PendingActivation
    current = type(user).objects.select_for_update().get(pk=user.pk)
    current.set_unusable_password()
    if deactivate:
        current.is_active = False
    current.save(update_fields=["password", "is_active"])
    APIKey.objects.filter(user_id=current.pk, revoked_at__isnull=True).update(revoked_at=timezone.now())
    PendingActivation.objects.filter(user_id=current.pk).delete()
    from .audit import audit_on_commit
    audit_on_commit("account_deactivated" if deactivate else "account_credentials_revoked", current.pk)
    return current


def deactivate_account(*, user):
    return revoke_credentials(user=user, deactivate=True)


@transaction.atomic
def reactivate_account(*, user):
    """Activate after revoking again; never restore any pre-reactivation password."""
    current = revoke_credentials(user=user)
    current.is_active = True
    current.save(update_fields=["is_active"])
    from .audit import audit_on_commit
    audit_on_commit("account_reactivated", current.pk)
    return current
