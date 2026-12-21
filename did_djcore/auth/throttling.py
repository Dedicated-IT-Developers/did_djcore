from django.utils.crypto import salted_hmac

from .rate_limit import consume, parse_api_rate, window_mode
from .audit import rate_event

from rest_framework.settings import api_settings
from rest_framework.throttling import SimpleRateThrottle



class SafeRateThrottle(SimpleRateThrottle):
    fail_closed = True

    def get_rate(self):
        """Read throttle rates when instantiated, including test overrides."""
        if not self.scope:
            return None
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope)

    def parse_rate(self, rate):
        return (None, None) if rate is None else parse_api_rate(rate)

    def private_key(self, ident):
        digest = salted_hmac("did_djcore.drf_throttle", f"{self.scope}:{ident}", algorithm="sha256").hexdigest()
        return f"core-throttle:v2:{digest}"

    def allow_request(self, request, view):
        self._retry_after = None
        mode = window_mode(api=True)
        if self.rate is None:
            return True
        if mode == "first_attempt":
            key = self.get_cache_key(request, view)
            if key is None:
                return True
            allowed, self._retry_after = consume(
                key, f"{self.num_requests}/{self.duration}s", mode="first_attempt"
            )
            return allowed
        try:
            allowed = super().allow_request(request, view)
            if not allowed:
                rate_event("rate_limit_denied")
            return allowed
        except Exception:
            # DRF's default wait() expects history/now even when cache.get failed.
            self._retry_after = self.duration
            from django.conf import settings
            core = getattr(settings, "CORE_CONFIG", {}).get("CORE", {})
            allowed = False if core.get("ENV") == "prod" else not self.fail_closed
            rate_event("rate_limit_unavailable", allowed=allowed)
            return allowed

    def wait(self):
        if self._retry_after is not None:
            return self._retry_after
        return super().wait()


class PublicRateThrottle(SafeRateThrottle):
    scope = "api_public"

    def get_cache_key(self, request, view):
        if getattr(request.user, "is_authenticated", False):
            return None
        return self.private_key(self.get_ident(request))


class InvitationNetworkRateThrottle(PublicRateThrottle):
    """Keep invitation submission bounded by IP, including authenticated callers."""

    def get_cache_key(self, request, view):
        return self.private_key(self.get_ident(request))


class AuthenticatedRateThrottle(SafeRateThrottle):
    scope = "api_authenticated"

    def get_cache_key(self, request, view):
        if not getattr(request.user, "is_authenticated", False):
            return None
        auth = getattr(request, "auth", None)
        ident = f"api-key:{auth.identifier}" if getattr(auth, "is_api_key", False) else str(request.user.pk)
        return self.private_key(ident)


class LoginRateThrottle(SafeRateThrottle):
    scope = "api_login"

    def get_cache_key(self, request, view):
        return self.private_key(self.get_ident(request))


class RegisterRateThrottle(SafeRateThrottle):
    scope = "api_register"

    def get_cache_key(self, request, view):
        return self.private_key(self.get_ident(request))


class PasswordResetRateThrottle(SafeRateThrottle):
    scope = "api_reset"

    def get_cache_key(self, request, view):
        return self.private_key(self.get_ident(request))


class InvitationSetupRateThrottle(PasswordResetRateThrottle):
    """Apply the configured API reset budget independently per invitation."""

    def get_cache_key(self, request, view):
        uidb64 = getattr(view, "kwargs", {}).get("uidb64")
        if not uidb64:
            return None
        return self.private_key(uidb64)
