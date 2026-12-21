from rest_framework.exceptions import PermissionDenied
from rest_framework.authentication import SessionAuthentication
from rest_framework_simplejwt.authentication import JWTAuthentication

from .lifecycle import enabled, restricted, recovery_allowed


def enforce(request, result):
    if result is not None and restricted(result[0]) and not recovery_allowed(request):
        raise PermissionDenied("Password change required.")
    return result


class LifecycleJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if enabled():
            from rest_framework.exceptions import AuthenticationFailed
            from rest_framework_simplejwt.settings import api_settings
            from rest_framework_simplejwt.utils import get_md5_hash_password
            if not user.is_active or validated_token.get(api_settings.REVOKE_TOKEN_CLAIM) != get_md5_hash_password(user.password):
                raise AuthenticationFailed("Account credentials are no longer valid.")
        return user

    def authenticate(self, request):
        return enforce(request, super().authenticate(request))


class LifecycleSessionAuthentication(SessionAuthentication):
    def authenticate(self, request):
        # Retains DRF session CSRF validation before returning an identity.
        return enforce(request, super().authenticate(request))
