from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection, models
from django.test import Client, RequestFactory, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from did_djcore.auth.lifecycle import deactivate_account, reactivate_account, restricted
from did_djcore.auth.services import change_password
from did_djcore.auth.api_keys import create_api_key
from did_djcore.auth.tokens import make_initial_password_token, resolve_initial_password_token
from did_djcore.models import PendingActivation

pytestmark = pytest.mark.django_db(transaction=True)
User = get_user_model()


@pytest.fixture
def lifecycle(settings, monkeypatch):
    # Disposable test schema only; no consumer model/migration changes.
    field = models.BooleanField(default=False)
    User.add_to_class("must_change_password", field)
    # SQLite schema editor rebuilds inherited AbstractUser fields in this sample;
    # add only the test-owned column, without rebuilding the consumer table.
    with connection.cursor() as cursor:
        cursor.execute('ALTER TABLE users_customuser ADD COLUMN must_change_password bool NOT NULL DEFAULT 0')
    settings.CORE_ACCOUNT_LIFECYCLE_ENABLED = True
    settings.CORE_PASSWORD_CHANGE_FIELD = "must_change_password"
    settings.CORE_PASSWORD_TRANSACTION_HOOKS = ["did_djcore.auth.lifecycle.clear_password_restriction"]
    settings.MIDDLEWARE = [*settings.MIDDLEWARE, "did_djcore.auth.lifecycle.PasswordLifecycleMiddleware"]
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "DEFAULT_AUTHENTICATION_CLASSES": [
        "did_djcore.auth.lifecycle_authentication.LifecycleJWTAuthentication",
        "did_djcore.auth.api_keys.APIKeyAuthentication",
    ]}
    from rest_framework.views import APIView
    from did_djcore.auth.lifecycle_authentication import LifecycleJWTAuthentication
    from did_djcore.auth.api_keys import APIKeyAuthentication
    monkeypatch.setattr(APIView, "authentication_classes", [LifecycleJWTAuthentication, APIKeyAuthentication])
    settings.ROOT_URLCONF = "tests.lifecycle_urls"
    try:
        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute('ALTER TABLE users_customuser DROP COLUMN must_change_password')
        User._meta.local_fields.remove(field)
        User._meta._expire_cache()
        delattr(User, "must_change_password")


def user(**kwargs):
    return User.objects.create_user(email=kwargs.pop("email", "lifecycle@example.com"),
                                   password="Old-long-password-123!", is_active=True, **kwargs)


def test_disabled_default():
    with override_settings(CORE_ACCOUNT_LIFECYCLE_ENABLED=False):
        assert not restricted(SimpleNamespace(is_authenticated=True, must_change_password=True))


def test_session_admin_recovery_and_atomic_clear(lifecycle):
    account = user(must_change_password=True, is_staff=True)
    client = Client()
    client.force_login(account)
    assert client.get("/admin/").status_code == 403
    assert client.get("/consumer-protected/").status_code == 403
    assert client.get("/auth/login/").status_code == 403
    assert client.get("/auth/change-password/").status_code == 200
    change_password(request=RequestFactory().post("/"), user=account, password="New-long-password-456!")
    account.refresh_from_db()
    assert not account.must_change_password
    assert account.check_password("New-long-password-456!")


def test_jwt_restriction_refresh_and_recovery(lifecycle):
    account = user(must_change_password=True)
    refresh = RefreshToken.for_user(account)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Bearer " + str(refresh.access_token))
    assert client.get("/api/auth/profile/").status_code == 403
    client.credentials()
    assert client.post("/api/auth/refresh/", {"refresh": str(refresh)}).status_code == 401
    client.credentials(HTTP_AUTHORIZATION="Bearer " + str(refresh.access_token))
    assert client.post("/api/auth/change-password/", {
        "current_password": "Old-long-password-123!", "new_password": "New-long-password-456!",
    }).status_code == 200
    account.refresh_from_db()
    assert not account.must_change_password
    assert client.get("/api/auth/profile/").status_code == 401


def test_failed_validation_and_hook_roll_back(lifecycle, settings):
    account = user(must_change_password=True)
    original = account.password
    with pytest.raises(ValidationError):
        change_password(request=None, user=account, password="1")
    def fail(event):
        raise RuntimeError("secret callback detail")
    settings.CORE_PASSWORD_TRANSACTION_HOOKS = ["did_djcore.auth.lifecycle.clear_password_restriction", fail]
    with pytest.raises(ValidationError, match="no password change"):
        change_password(request=None, user=account, password="New-long-password-456!")
    account.refresh_from_db()
    assert account.must_change_password and account.password == original


def test_revocation_and_reactivation_do_not_restore_credentials(lifecycle):
    account = user()
    other = user(email="unrelated@example.com")
    key, _ = create_api_key(user=account, name="owned", scopes=["profile"])
    other_key, _ = create_api_key(user=other, name="other")
    refresh = RefreshToken.for_user(account)
    client = Client()
    client.force_login(account)
    stale = User.objects.get(pk=account.pk)
    account = deactivate_account(user=account)
    assert not account.is_active and not account.has_usable_password()
    account = reactivate_account(user=account)
    assert account.is_active and not account.has_usable_password()
    assert "_auth_user_id" not in client.get("/auth/change-password/").wsgi_request.session
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION="Bearer " + str(refresh.access_token))
    assert api.get("/api/auth/profile/").status_code == 401
    api.credentials()
    assert api.post("/api/auth/refresh/", {"refresh": str(refresh)}).status_code == 401
    key.refresh_from_db()
    other_key.refresh_from_db()
    assert not key.is_active and other_key.is_active
    with pytest.raises(ValidationError):
        change_password(request=None, user=stale, password="New-long-password-456!")


def test_cancelled_invitation_does_not_revive(lifecycle):
    account = user()
    account.is_active = False
    account.set_unusable_password()
    account.save()
    PendingActivation.objects.create(user=account, requires_password_setup=True)
    uid, token = make_initial_password_token(account)
    assert resolve_initial_password_token(uid, token, max_age=3600)
    account = deactivate_account(user=account)
    PendingActivation.objects.create(user=account, requires_password_setup=True)
    assert resolve_initial_password_token(uid, token, max_age=3600) is None


def test_restricted_api_key_rejected(lifecycle):
    account = user()
    _, credential = create_api_key(user=account, name="owned", scopes=["profile"])
    account.must_change_password = True
    account.save(update_fields=["must_change_password"])
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="ApiKey " + credential)
    assert client.get("/api/auth/profile/").status_code == 401


def test_reset_and_setup_clear_restrictions(lifecycle):
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.http import urlsafe_base64_encode
    from django.utils.encoding import force_bytes
    from did_djcore.auth.services import confirm_password_reset, complete_initial_password_setup
    account = user(must_change_password=True)
    uid = urlsafe_base64_encode(force_bytes(account.pk))
    token = default_token_generator.make_token(account)
    assert confirm_password_reset(request=None, uidb64=uid, token=token, password="Reset-long-password-789!")
    account.refresh_from_db()
    assert not account.must_change_password
    account.is_active = False
    account.must_change_password = True
    account.set_unusable_password()
    account.save()
    PendingActivation.objects.create(user=account, requires_password_setup=True)
    uid, token = make_initial_password_token(account)
    assert complete_initial_password_setup(request=None, uidb64=uid, token=token, password="Setup-long-password-789!")
    account.refresh_from_db()
    assert account.is_active and not account.must_change_password
    assert complete_initial_password_setup(request=None, uidb64=uid, token=token, password="Setup-long-password-789!") is None


def test_hybrid_csrf_and_custom_route(lifecycle, monkeypatch):
    from rest_framework.views import APIView
    from did_djcore.auth.lifecycle_authentication import LifecycleSessionAuthentication
    monkeypatch.setattr(APIView, "authentication_classes", [LifecycleSessionAuthentication])
    account = user(must_change_password=True)
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(account)
    assert client.get("/api/auth/profile/").status_code == 403
    assert client.post("/api/auth/change-password/", {
        "current_password": "Old-long-password-123!", "new_password": "New-long-password-456!",
    }).status_code == 403
    account.refresh_from_db()
    assert account.must_change_password


def test_lifecycle_configuration_checks(lifecycle, settings):
    from did_djcore.checks import lifecycle_checks
    assert lifecycle_checks(None) == []
    settings.CORE_PASSWORD_TRANSACTION_HOOKS = []
    assert "core.E032" in {item.id for item in lifecycle_checks(None)}
    settings.CORE_PASSWORD_CHANGE_FIELD = "is_staff"
    assert "core.E031" in {item.id for item in lifecycle_checks(None)}
    settings.SIMPLE_JWT = {**settings.SIMPLE_JWT, "CHECK_REVOKE_TOKEN": False}
    assert "core.E034" in {item.id for item in lifecycle_checks(None)}


def test_revoke_rolls_back_with_outer_transaction(lifecycle):
    from django.db import transaction
    account = user()
    original = account.password
    key, _ = create_api_key(user=account, name="keep")
    with pytest.raises(RuntimeError):
        with transaction.atomic():
            deactivate_account(user=account)
            raise RuntimeError("rollback")
    account.refresh_from_db()
    key.refresh_from_db()
    assert account.is_active and account.password == original and key.is_active


def test_existing_tokens_missing_version_fail_closed(lifecycle, settings):
    from rest_framework_simplejwt.settings import api_settings
    account = user()
    refresh = RefreshToken.for_user(account)
    del refresh[api_settings.REVOKE_TOKEN_CLAIM]
    settings.SIMPLE_JWT = {**settings.SIMPLE_JWT, "CHECK_REVOKE_TOKEN": False}
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Bearer " + str(refresh.access_token))
    assert client.get("/api/auth/profile/").status_code == 401
    client.credentials()
    assert client.post("/api/auth/refresh/", {"refresh": str(refresh)}).status_code == 401


def test_builder_installs_lifecycle_only_when_opted_in(monkeypatch):
    from did_djcore.settings.builder import build_settings
    monkeypatch.setenv("CORE_ACCOUNT_LIFECYCLE_ENABLED", "false")
    assert "did_djcore.auth.lifecycle.PasswordLifecycleMiddleware" not in build_settings()["MIDDLEWARE"]
    monkeypatch.setenv("CORE_ACCOUNT_LIFECYCLE_ENABLED", "true")
    config = build_settings()
    assert config["CORE_ACCOUNT_LIFECYCLE_ENABLED"] is True
    assert "did_djcore.auth.lifecycle.PasswordLifecycleMiddleware" in config["MIDDLEWARE"]
    assert "did_djcore.auth.lifecycle_authentication.LifecycleJWTAuthentication" in config["REST_FRAMEWORK"]["DEFAULT_AUTHENTICATION_CLASSES"]


def test_reactivation_reset_recovery_and_new_invitation(lifecycle, monkeypatch):
    from did_djcore.auth import services
    account = user(must_change_password=True)
    account = deactivate_account(user=account)
    account = reactivate_account(user=account)
    sent = []
    monkeypatch.setattr(services, "send_password_reset_email", lambda request, account, uid, token: sent.append((uid, token)))
    assert services.request_password_reset(request=None, email=account.email)
    assert services.confirm_password_reset(request=None, uidb64=sent[0][0], token=sent[0][1], password="Recovered-long-password-123!")
    account.refresh_from_db()
    assert account.check_password("Recovered-long-password-123!") and not account.must_change_password
    assert Client().login(email=account.email, password="Recovered-long-password-123!")
    account = deactivate_account(user=account)
    PendingActivation.objects.create(user=account, requires_password_setup=True)
    uid, token = make_initial_password_token(account)
    assert services.complete_initial_password_setup(request=None, uidb64=uid, token=token, password="Reinvited-long-password-456!")
    assert services.complete_initial_password_setup(request=None, uidb64=uid, token=token, password="Reinvited-long-password-456!") is None
