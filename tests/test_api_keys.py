from __future__ import annotations

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import path
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from did_djcore.auth.api_keys import (
    APIKeyAuthentication,
    APIKeyScopePermission,
    create_api_key,
    rotate_api_key,
)


pytestmark = pytest.mark.django_db
User = get_user_model()


class ConsumerRecordsView(APIView):
    """Minimal consumer endpoint showing explicit API-key scope enforcement."""

    authentication_classes = [APIKeyAuthentication]
    permission_classes = [IsAuthenticated, APIKeyScopePermission]
    api_key_scopes = ("records:read",)

    def get(self, request):
        return Response({"owner": request.user.email})


class ConsumerUnscopedView(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [IsAuthenticated, APIKeyScopePermission]

    def get(self, request):
        return Response({"owner": request.user.email})


urlpatterns = [
    path("consumer/records/", ConsumerRecordsView.as_view()),
    path("consumer/unscoped/", ConsumerUnscopedView.as_view()),
]


def _key(*, email="service@example.com", scopes=("records:read",), expires_at=None):
    user = User.objects.create_user(
        email=email,
        password="A-long-test-password-123!",
        is_active=True,
    )
    record, value = create_api_key(
        user=user,
        name="consumer records",
        scopes=scopes,
        expires_at=expires_at,
    )
    return user, record, value


def test_consumer_scope_controls_authorized_endpoint(settings):
    settings.ROOT_URLCONF = "tests.test_api_keys"
    _, _, value = _key(scopes=("records:read",))
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {value}")
    assert client.get("/consumer/records/").status_code == 200

    _, _, limited_value = _key(email="write-service@example.com", scopes=("records:write",))
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {limited_value}")
    assert client.get("/consumer/records/").status_code == 403

    _, _, unscoped_value = _key(email="unscoped-service@example.com", scopes=("records:read",))
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {unscoped_value}")
    assert client.get("/consumer/unscoped/").status_code == 403


def test_consumer_key_expiry_and_revocation_are_rejected(settings):
    settings.ROOT_URLCONF = "tests.test_api_keys"
    _, expired, expired_value = _key(
        expires_at=timezone.now() + timedelta(minutes=5)
    )
    expired.expires_at = timezone.now() - timedelta(seconds=1)
    expired.save(update_fields=["expires_at"])

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {expired_value}")
    assert client.get("/consumer/records/").status_code == 401

    _, revoked, revoked_value = _key(email="revoked-service@example.com")
    revoked.revoke()
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {revoked_value}")
    assert client.get("/consumer/records/").status_code == 401


def test_consumer_key_rejects_inactive_owner_and_does_not_store_plaintext(settings):
    settings.ROOT_URLCONF = "tests.test_api_keys"
    user, record, value = _key()
    assert value not in record.secret_hash
    user.is_active = False
    user.save(update_fields=["is_active"])

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {value}")
    assert client.get("/consumer/records/").status_code == 401


def test_consumer_key_rotation_revokes_old_value_and_preserves_scope(settings):
    settings.ROOT_URLCONF = "tests.test_api_keys"
    _, record, old_value = _key()
    old_expiry = record.expires_at
    replacement, new_value = rotate_api_key(record)

    assert replacement.pk != record.pk
    assert replacement.scopes == ["records:read"]
    assert replacement.expires_at == old_expiry
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {old_value}")
    assert client.get("/consumer/records/").status_code == 401
    client.credentials(HTTP_AUTHORIZATION=f"ApiKey {new_value}")
    assert client.get("/consumer/records/").status_code == 200

