from django.conf import settings
from django.db import models
from django.utils import timezone


class PendingActivation(models.Model):
    """Durable evidence that package registration is awaiting activation."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="core_pending_activation",
    )
    requires_password_setup = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "pending account activation"
        verbose_name_plural = "pending account activations"


class APIKey(models.Model):
    """A revocable API credential whose secret is never stored in plaintext."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="core_api_keys")
    name = models.CharField(max_length=100)
    identifier = models.CharField(max_length=32, unique=True)
    secret_hash = models.CharField(max_length=64)
    scopes = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_api_key(self) -> bool:
        return True

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None and (self.expires_at is None or self.expires_at > timezone.now())

    def revoke(self) -> None:
        if self.revoked_at is None:
            self.revoked_at = timezone.now()
            self.save(update_fields=["revoked_at"])
            from .auth.audit import audit_on_commit
            audit_on_commit("api_key_revoked", self.user_id, using=self._state.db or "default")

    class Meta:
        verbose_name = "API key"
        verbose_name_plural = "API keys"
