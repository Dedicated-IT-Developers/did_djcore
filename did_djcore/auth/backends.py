from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import ImproperlyConfigured
from django.db.models import Q

from .extensions import login_mode


class EmailBackend(ModelBackend):
    """Authenticate against the configured user model using email."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = (kwargs.get("email") or username or "").strip().lower()
        if not email or password is None:
            return None

        user_model = get_user_model()
        try:
            if login_mode() == "email_or_username":
                fields = {field.name for field in user_model._meta.concrete_fields}
                if "username" not in fields:
                    raise ImproperlyConfigured("email_or_username requires a concrete username field on AUTH_USER_MODEL.")
                matches = list(user_model.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).distinct()[:2])
                if len(matches) != 1:
                    user_model().set_password(password)
                    return None
                user = matches[0]
            else:
                user = user_model.objects.get(email__iexact=email)
        except (user_model.DoesNotExist, user_model.MultipleObjectsReturned):
            # Match the configured password-hasher work of an existing-user
            # check without persisting a sentinel account.
            user_model().set_password(password)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
