from hashlib import sha256

from rest_framework.settings import api_settings
from rest_framework.throttling import SimpleRateThrottle



class SafeRateThrottle(SimpleRateThrottle):
    fail_closed = True

    def get_rate(self):
        """Read throttle rates when instantiated, including test overrides."""
        if not self.scope:
            return None
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope)

    def allow_request(self, request, view):
        try:
            return super().allow_request(request, view)
        except Exception:
            return not self.fail_closed


class PublicRateThrottle(SafeRateThrottle):
    scope = "api_public"

    def get_cache_key(self, request, view):
        if getattr(request.user, "is_authenticated", False):
            return None
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class InvitationNetworkRateThrottle(PublicRateThrottle):
    """Keep invitation submission bounded by IP, including authenticated callers."""

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class AuthenticatedRateThrottle(SafeRateThrottle):
    scope = "api_authenticated"

    def get_cache_key(self, request, view):
        if not getattr(request.user, "is_authenticated", False):
            return None
        auth = getattr(request, "auth", None)
        ident = f"api-key:{auth.identifier}" if getattr(auth, "is_api_key", False) else str(request.user.pk)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class LoginRateThrottle(SafeRateThrottle):
    scope = "api_login"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class RegisterRateThrottle(SafeRateThrottle):
    scope = "api_register"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class PasswordResetRateThrottle(SafeRateThrottle):
    scope = "api_reset"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class InvitationSetupRateThrottle(PasswordResetRateThrottle):
    """Apply the configured API reset budget independently per invitation."""

    def get_cache_key(self, request, view):
        uidb64 = getattr(view, "kwargs", {}).get("uidb64")
        if not uidb64:
            return None
        identifier = sha256(str(uidb64).encode("utf-8")).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": identifier}
