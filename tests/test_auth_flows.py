from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.test import Client
from django.test import RequestFactory, override_settings
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from rest_framework.test import APIClient
from did_djcore.auth.tokens import make_activation_token


pytestmark = pytest.mark.django_db
User = get_user_model()


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


def make_user(email="person@example.com", password="A-long-test-password-123!", **extra):
    fields = {
        "first_name": "Test",
        "last_name": "Person",
        "is_active": True,
        **extra,
    }
    return User.objects.create_user(
        email=email,
        password=password,
        **fields,
    )


def test_session_registration_activation_login_and_logout():
    client = Client()
    response = client.post(
        reverse("core_auth:register"),
        {
            "email": "New.User@example.com",
            "first_name": "New",
            "last_name": "User",
            "password1": "A-long-test-password-123!",
            "password2": "A-long-test-password-123!",
        },
    )
    assert response.status_code == 302
    user = User.objects.get(email="new.user@example.com")
    assert not user.is_active

    uid, token = make_activation_token(user)
    response = client.get(reverse("core_auth:activate", kwargs={"uidb64": uid, "token": token}))
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.is_active

    response = client.post(
        reverse("core_auth:login"),
        {"email": user.email, "password": "A-long-test-password-123!"},
    )
    assert response.status_code == 302
    assert "_auth_user_id" in client.session

    response = client.post(reverse("core_auth:logout"))
    assert response.status_code == 302
    assert "_auth_user_id" not in client.session


def test_session_password_reset_changes_password():
    user = make_user()
    client = Client()
    response = client.post(
        reverse("core_auth:password_reset_request"),
        {"email": user.email},
    )
    assert response.status_code == 302

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    response = client.post(
        reverse("core_auth:password_reset_confirm", kwargs={"uidb64": uid, "token": token}),
        {
            "new_password": "A-new-test-password-456!",
            "confirm_password": "A-new-test-password-456!",
        },
    )
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.check_password("A-new-test-password-456!")


def test_session_login_does_not_disclose_inactive_account():
    user = make_user(email="inactive@example.com", is_active=False)
    response = Client().post(
        reverse("core_auth:login"),
        {"email": user.email, "password": "A-long-test-password-123!"},
    )
    content = response.content.decode()
    assert response.status_code == 200
    assert "Invalid email or password." in content
    assert "verify your email" not in content.lower()


def test_api_registration_login_profile_refresh_and_logout():
    client = APIClient()
    response = client.post(
        "/api/auth/register/",
        {
            "email": "api.user@example.com",
            "first_name": "API",
            "last_name": "User",
            "password": "A-long-test-password-123!",
        },
        format="json",
    )
    assert response.status_code == 201
    user = User.objects.get(email="api.user@example.com")
    user.is_active = True
    user.save(update_fields=["is_active"])

    response = client.post(
        "/api/auth/login/",
        {"email": user.email, "password": "A-long-test-password-123!"},
        format="json",
    )
    assert response.status_code == 200
    access, refresh = response.data["access"], response.data["refresh"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    response = client.get("/api/auth/profile/")
    assert response.status_code == 200
    assert response.data["email"] == user.email

    client.credentials()
    response = client.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
    assert response.status_code == 200
    rotated_refresh = response.data["refresh"]
    assert rotated_refresh != refresh

    response = client.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
    assert response.status_code == 401

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    response = client.post("/api/auth/logout/", {"refresh": rotated_refresh}, format="json")
    assert response.status_code == 200


def test_api_password_change_revokes_existing_refresh_token():
    user = make_user()
    client = APIClient()
    login = client.post(
        "/api/auth/login/",
        {"email": user.email, "password": "A-long-test-password-123!"},
        format="json",
    )
    assert login.status_code == 200
    access, refresh = login.data["access"], login.data["refresh"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    response = client.post(
        "/api/auth/change-password/",
        {
            "current_password": "A-long-test-password-123!",
            "new_password": "A-new-test-password-456!",
        },
        format="json",
    )
    assert response.status_code == 200
    client.credentials()
    response = client.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
    assert response.status_code == 401


def test_api_login_does_not_disclose_inactive_account():
    user = make_user(email="inactive-api@example.com", is_active=False)
    response = APIClient().post(
        "/api/auth/login/",
        {"email": user.email, "password": "A-long-test-password-123!"},
        format="json",
    )
    assert response.status_code == 401
    assert response.data == {"error": "invalid_credentials"}


def test_api_identifier_budget_is_shared_across_client_ips():
    user = make_user(email="shared@example.com")
    client = APIClient()
    with override_settings(
        CORE_CONFIG={
            "CORE": {
                "AUTH_LOGIN_RATE": "50/m",
                "AUTH_LOGIN_IDENTIFIER_RATE": "2/m",
            }
        }
    ):
        first = client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "wrong-password"},
            format="json",
            REMOTE_ADDR="198.51.100.10",
        )
        second = client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "wrong-password"},
            format="json",
            REMOTE_ADDR="198.51.100.11",
        )
        third = client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "wrong-password"},
            format="json",
            REMOTE_ADDR="198.51.100.12",
        )
    assert first.status_code == 401
    assert second.status_code == 401
    assert third.status_code == 429
    assert third["Retry-After"]


def test_documented_profile_applies_all_api_throttle_layers_to_100_users():
    _distinct_users()
    login_responses = [
        APIClient().post(
            "/api/auth/login/",
            {"email": f"limit-user-{index}@example.com", "password": "wrong-password"},
            format="json",
            REMOTE_ADDR="198.51.100.30",
        )
        for index in range(100)
    ]
    register_responses = [
        APIClient().post(
            "/api/auth/register/",
            {
                "email": f"combined-limit-user-{index}@example.com",
                "first_name": "Limit",
                "last_name": "User",
                "password": "A-long-test-password-123!",
            },
            format="json",
            REMOTE_ADDR="198.51.100.31",
        )
        for index in range(100)
    ]
    assert [response.status_code for response in login_responses[:10]] == [401] * 10
    assert all(response.status_code == 429 for response in login_responses[10:])
    assert [response.status_code for response in register_responses[:5]] == [201] * 5
    assert all(response.status_code == 429 for response in register_responses[5:])


def test_documented_identifier_profile_spans_different_client_ips(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(
        "did_djcore.auth.rate_limit.time",
        SimpleNamespace(time=lambda: 2_000_000_000.0),
    )
    user = make_user(email="documented-profile@example.com")
    responses = [
        APIClient().post(
            "/api/auth/login/",
            {"email": user.email, "password": "wrong-password"},
            format="json",
            REMOTE_ADDR=f"198.51.100.{40 + index}",
        )
        for index in range(21)
    ]
    assert all(response.status_code == 401 for response in responses[:20])
    assert responses[20].status_code == 429


def test_classroom_profile_allows_100_valid_users_across_session_and_api():
    users = [
        make_user(email=f"classroom-user-{index}@example.com")
        for index in range(100)
    ]
    classroom_core = {
        "PUBLIC_ORIGIN": "http://testserver",
        "AUTH_LOGIN_RATE": "120/m",
        "AUTH_REGISTER_RATE": "120/m",
        "AUTH_LOGIN_IDENTIFIER_RATE": "20/m",
        "AUTH_REGISTER_IDENTIFIER_RATE": "5/h",
    }
    classroom_drf = {
        "DEFAULT_THROTTLE_RATES": {
            "api_login": "120/min",
            "api_register": "120/min",
        }
    }
    with override_settings(
        CORE_CONFIG={"CORE": classroom_core},
        REST_FRAMEWORK=classroom_drf,
        MAILERS={
            "default": {
                "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
                "OPTIONS": {},
            }
        },
    ):
        session_logins = [
            Client().post(
                reverse("core_auth:login"),
                {"email": user.email, "password": "A-long-test-password-123!"},
                REMOTE_ADDR="198.51.100.50",
            )
            for user in users
        ]
        api_logins = [
            APIClient().post(
                "/api/auth/login/",
                {"email": user.email, "password": "A-long-test-password-123!"},
                format="json",
                REMOTE_ADDR="198.51.100.51",
            )
            for user in users
        ]
        session_registrations = [
            Client().post(
                reverse("core_auth:register"),
                {
                    "email": f"classroom-session-{index}@example.com",
                    "first_name": "Classroom",
                    "last_name": "User",
                    "password1": "A-long-test-password-123!",
                    "password2": "A-long-test-password-123!",
                },
                REMOTE_ADDR="198.51.100.52",
            )
            for index in range(100)
        ]
        api_registrations = [
            APIClient().post(
                "/api/auth/register/",
                {
                    "email": f"classroom-api-{index}@example.com",
                    "first_name": "Classroom",
                    "last_name": "User",
                    "password": "A-long-test-password-123!",
                },
                format="json",
                REMOTE_ADDR="198.51.100.53",
            )
            for index in range(100)
        ]

    assert [response.status_code for response in session_logins] == [302] * 100
    assert [response.status_code for response in api_logins] == [200] * 100
    assert [response.status_code for response in session_registrations] == [302] * 100
    assert [response.status_code for response in api_registrations] == [201] * 100


def _distinct_users(count=100):
    return [
        make_user(email=f"limit-user-{index}@example.com")
        for index in range(count)
    ]


def _freeze_rate_limit_window(monkeypatch):
    # Keep package fixed-window requests inside the same window rather than
    # depending on the wall-clock second at which CI starts the test.
    import time
    from types import SimpleNamespace

    now = time.time()
    monkeypatch.setattr(
        "did_djcore.auth.rate_limit.time", SimpleNamespace(time=lambda: now)
    )


def test_session_login_network_limit_covers_100_distinct_users(monkeypatch):
    _freeze_rate_limit_window(monkeypatch)
    _distinct_users()
    responses = [
        Client().post(
            reverse("core_auth:login"),
            {"email": f"limit-user-{index}@example.com", "password": "wrong-password"},
            REMOTE_ADDR="198.51.100.20",
        )
        for index in range(100)
    ]
    assert [response.status_code for response in responses[:10]] == [200] * 10
    assert all(response.status_code == 429 for response in responses[10:])


def test_session_register_network_limit_covers_100_distinct_users(monkeypatch):
    _freeze_rate_limit_window(monkeypatch)
    responses = [
        Client().post(
            reverse("core_auth:register"),
            {
                "email": f"new-limit-user-{index}@example.com",
                "first_name": "Limit",
                "last_name": "User",
                "password1": "A-long-test-password-123!",
                "password2": "A-long-test-password-123!",
            },
            REMOTE_ADDR="198.51.100.21",
        )
        for index in range(100)
    ]
    assert [response.status_code for response in responses[:5]] == [302] * 5
    assert all(response.status_code == 429 for response in responses[5:])


@pytest.mark.parametrize(
    ("endpoint", "payload_factory", "package_rate", "drf_rate", "allowed"),
    [
        (
            "/api/auth/login/",
            lambda index: {
                "email": f"limit-user-{index}@example.com",
                "password": "wrong-password",
            },
            # Keep this burst test deterministic even if password hashing and
            # the full suite cross a wall-clock minute boundary.
            "10/h",
            "1000/min",
            10,
        ),
        (
            "/api/auth/register/",
            lambda index: {
                "email": f"api-limit-user-{index}@example.com",
                "first_name": "Limit",
                "last_name": "User",
                "password": "A-long-test-password-123!",
            },
            # Registration hashes a real password; avoid crossing the fixed
            # minute boundary while the 100-request integration test runs.
            "5/h",
            "1000/min",
            5,
        ),
    ],
)
def test_api_package_network_limit_covers_100_distinct_users(
    endpoint, payload_factory, package_rate, drf_rate, allowed
):
    if endpoint.endswith("login/"):
        _distinct_users()
    with override_settings(
        REST_FRAMEWORK={
            "DEFAULT_THROTTLE_RATES": {
                "api_login": drf_rate,
                "api_register": drf_rate,
            }
        },
        CORE_CONFIG={
            "CORE": {
                "PUBLIC_ORIGIN": "http://testserver",
                "AUTH_LOGIN_RATE": package_rate,
                "AUTH_REGISTER_RATE": package_rate,
            }
        },
    ):
        responses = [
            APIClient().post(
                endpoint,
                payload_factory(index),
                format="json",
                REMOTE_ADDR="198.51.100.22",
            )
            for index in range(100)
        ]
    assert sum(response.status_code != 429 for response in responses) == allowed
    assert all(response.status_code == 429 for response in responses[allowed:])


@pytest.mark.parametrize(
    ("endpoint", "payload_factory", "package_rate", "drf_rate", "allowed"),
    [
        (
            "/api/auth/login/",
            lambda index: {
                "email": f"drf-limit-user-{index}@example.com",
                "password": "wrong-password",
            },
            "1000/m",
            "10/min",
            10,
        ),
        (
            "/api/auth/register/",
            lambda index: {
                "email": f"drf-api-limit-user-{index}@example.com",
                "first_name": "Limit",
                "last_name": "User",
                "password": "A-long-test-password-123!",
            },
            "1000/m",
            "5/min",
            5,
        ),
    ],
)
def test_api_drf_network_limit_covers_100_distinct_users(
    endpoint, payload_factory, package_rate, drf_rate, allowed
):
    if endpoint.endswith("login/"):
        _distinct_users()
    with override_settings(
        REST_FRAMEWORK={
            "DEFAULT_THROTTLE_RATES": {
                "api_login": drf_rate,
                "api_register": drf_rate,
            }
        },
        CORE_CONFIG={
            "CORE": {
                "PUBLIC_ORIGIN": "http://testserver",
                "AUTH_LOGIN_RATE": package_rate,
                "AUTH_REGISTER_RATE": package_rate,
            }
        },
    ):
        responses = [
            APIClient().post(
                endpoint,
                payload_factory(index),
                format="json",
                REMOTE_ADDR="198.51.100.23",
            )
            for index in range(100)
        ]
    assert sum(response.status_code != 429 for response in responses) == allowed
    assert all(response.status_code == 429 for response in responses[allowed:])


def test_api_role_permission_allows_admin_and_denies_regular_user():
    regular = make_user(email="regular@example.com", role="customer")
    admin = make_user(email="admin@example.com", role="admin")
    client = APIClient()

    for user, expected in ((regular, 403), (admin, 200)):
        response = client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "A-long-test-password-123!"},
            format="json",
        )
        assert response.status_code == 200
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        response = client.get("/api/auth/admin-only/")
        assert response.status_code == expected
        client.credentials()


def test_public_registration_and_activation_resend_switches_are_independent():
    client = Client()
    with override_settings(
        CORE_CONFIG={"CORE": {
            "AUTH_PUBLIC_REGISTRATION_ENABLED": False,
            "PUBLIC_ORIGIN": "http://testserver",
        }}
    ):
        assert client.get(reverse("core_auth:register")).status_code == 404
        assert client.post(reverse("core_auth:register"), {}).status_code == 404
        assert client.get(reverse("core_auth:activation_resend")).status_code == 200
        assert client.post(
            reverse("core_auth:activation_resend"), {"email": "unknown@example.com"}
        ).status_code == 302

    with override_settings(
        CORE_CONFIG={"CORE": {
            "AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED": False,
            "PUBLIC_ORIGIN": "http://testserver",
        }}
    ):
        assert client.get(reverse("core_auth:register")).status_code == 200
        assert client.get(reverse("core_auth:activation_resend")).status_code == 404
        assert client.post(
            reverse("core_auth:activation_resend"), {"email": "unknown@example.com"}
        ).status_code == 404


@pytest.mark.parametrize("method", ["get", "post", "put", "options"])
def test_disabled_api_registration_is_hidden_for_read_and_write_methods(method):
    with override_settings(
        CORE_CONFIG={"CORE": {
            "AUTH_PUBLIC_REGISTRATION_ENABLED": False,
            "PUBLIC_ORIGIN": "http://testserver",
        }}
    ):
        response = getattr(APIClient(), method)(
            "/api/auth/register/",
            {
                "email": "disabled@example.com",
                "first_name": "Disabled",
                "last_name": "Registration",
                "password": "A-long-test-password-123!",
            },
            format="json",
        )
    assert response.status_code == 404
    assert not User.objects.filter(email="disabled@example.com").exists()


def test_initial_password_invitation_activates_once_only_after_setting_password():
    from did_djcore.auth.services import send_initial_password_setup
    from did_djcore.models import PendingActivation
    from django.core import mail

    user = User(email="invited@example.com", first_name="Invite", last_name="Member", is_active=False)
    user.set_unusable_password()
    user.save()
    request = RequestFactory().post("/admin/invite/")
    with override_settings(
        MAILERS={
            "default": {
                "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
                "OPTIONS": {},
            }
        }
    ):
        send_initial_password_setup(request=request, user=user)
        pending = PendingActivation.objects.get(user=user)
        assert pending.requires_password_setup is True
        assert len(mail.outbox) == 1
        link = next(
            part
            for part in mail.outbox[0].body.split()
            if "/auth/invitation/set-password/" in part
        )
        path = link.removeprefix("http://testserver")
        uidb64, token = path.strip("/").split("/")[-2:]
        client = Client()
        activation_uid, activation_token = make_activation_token(user)
        invalid_activation = client.get(reverse(
            "core_auth:activate",
            kwargs={"uidb64": activation_uid, "token": activation_token},
        ))
        user.refresh_from_db()
        assert invalid_activation.status_code == 302
        assert user.is_active is False
        assert user.has_usable_password() is False

        setup_url = reverse(
            "core_auth:initial_password_setup", kwargs={"uidb64": uidb64, "token": token}
        )
        assert client.get(setup_url).status_code == 200
        user.refresh_from_db()
        assert user.is_active is False
        assert user.has_usable_password() is False
        completed = client.post(
            setup_url,
            {
                "new_password": "A-new-invited-password-456!",
                "confirm_password": "A-new-invited-password-456!",
            },
        )
        assert completed.status_code == 302

    user.refresh_from_db()
    assert user.is_active is True
    assert user.check_password("A-new-invited-password-456!")
    assert not PendingActivation.objects.filter(user=user).exists()
    assert Client().get(setup_url).status_code == 400


def test_initial_password_completion_locks_invitation_state_before_consuming(monkeypatch):
    from did_djcore.auth import services
    from did_djcore.auth.tokens import make_initial_password_token
    from did_djcore.models import PendingActivation

    user = User(email="locked-invite@example.com", first_name="Locked", last_name="Invite")
    user.set_unusable_password()
    user.save()
    PendingActivation.objects.create(user=user, requires_password_setup=True)
    uidb64, token = make_initial_password_token(user)
    real_resolver = services.resolve_initial_password_token
    lock_requests = []

    def track_resolver_lock(*args, **kwargs):
        lock_requests.append(kwargs.get("for_update", False))
        return real_resolver(*args, **kwargs)

    monkeypatch.setattr(services, "resolve_initial_password_token", track_resolver_lock)
    completed = services.complete_initial_password_setup(
        request=RequestFactory().post("/auth/invitation/set-password/"),
        uidb64=uidb64,
        token=token,
        password="A-valid-invited-password-456!",
    )

    assert completed is not None
    assert lock_requests == [True]


def test_api_initial_password_invitation_uses_same_single_use_service():
    from did_djcore.auth.services import send_initial_password_setup
    from django.core import mail

    user = User(email="api-invited@example.com", first_name="API", last_name="Invite", is_active=False)
    user.set_unusable_password()
    user.save()
    with override_settings(
        MAILERS={
            "default": {
                "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
                "OPTIONS": {},
            }
        }
    ):
        send_initial_password_setup(
            request=RequestFactory().post("/admin/invite/"), user=user, api=True
        )
        link = next(
            part
            for part in mail.outbox[0].body.split()
            if "/api/auth/invitation/set-password/" in part
        )
        path = link.removeprefix("http://testserver")
        uidb64, token = path.strip("/").split("/")[-2:]
        endpoint = f"/api/auth/invitation/set-password/{uidb64}/{token}/"
        api_client = APIClient()
        assert api_client.get(endpoint).status_code == 200
        user.refresh_from_db()
        assert user.is_active is False
        assert user.has_usable_password() is False
        response = api_client.post(
            endpoint,
            {"password": "A-new-invited-password-456!"},
            format="json",
        )
        assert response.status_code == 200
        replay = api_client.post(
            endpoint,
            {"password": "Another-new-password-789!"},
            format="json",
        )
        assert replay.status_code == 400
    user.refresh_from_db()
    assert user.check_password("A-new-invited-password-456!")


def test_initial_password_invitation_rejects_active_or_credentialed_users():
    from did_djcore.auth.services import send_initial_password_setup
    from did_djcore.models import PendingActivation

    active_user = make_user(email="already-active@example.com")
    with pytest.raises(ValueError, match="inactive user"):
        send_initial_password_setup(request=RequestFactory().post("/admin/invite/"), user=active_user)

    inactive_with_password = User(
        email="credentialed@example.com",
        first_name="Credentialed",
        last_name="User",
        is_active=False,
    )
    inactive_with_password.set_password("A-long-test-password-123!")
    inactive_with_password.save()
    with pytest.raises(ValueError, match="inactive user"):
        send_initial_password_setup(
            request=RequestFactory().post("/admin/invite/"), user=inactive_with_password
        )
    assert not PendingActivation.objects.filter(user=inactive_with_password).exists()


def test_api_invitation_throttles_are_per_invitation_for_shared_ip():
    from django.core import mail
    from did_djcore.auth.services import send_initial_password_setup

    users = []
    with override_settings(
        MAILERS={
            "default": {
                "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
                "OPTIONS": {},
            }
        }
    ):
        mail.outbox.clear()
        for index in range(6):
            user = User(
                email=f"shared-invitation-{index}@example.com",
                first_name="Shared",
                last_name="Invitation",
                is_active=False,
            )
            user.set_unusable_password()
            user.save()
            users.append(user)
            send_initial_password_setup(
                request=RequestFactory().post("/admin/invite/"), user=user, api=True
            )

        endpoints = []
        for message in mail.outbox:
            link = next(
                part
                for part in message.body.split()
                if "/api/auth/invitation/set-password/" in part
            )
            endpoints.append(link.removeprefix("http://testserver"))
        client = APIClient()
        responses = [
            client.post(endpoint, {"password": "A-new-invited-password-456!"}, format="json")
            for endpoint in endpoints
        ]
    assert [response.status_code for response in responses] == [200] * 6
    for user in users:
        user.refresh_from_db()
        assert user.is_active


def test_hybrid_session_and_jwt_authentication_keep_csrf_and_mode_boundaries():
    user = make_user(email="hybrid@example.com")
    browser = Client(enforce_csrf_checks=True)
    browser.get(reverse("core_auth:login"))
    csrf_token = browser.cookies["csrftoken"].value
    payload = {"email": user.email, "password": "A-long-test-password-123!"}

    assert browser.post(reverse("core_auth:login"), payload).status_code == 403
    assert browser.post(
        reverse("core_auth:login"), payload, HTTP_X_CSRFTOKEN=csrf_token
    ).status_code == 302
    csrf_token = browser.cookies["csrftoken"].value
    session_cookie = browser.cookies["sessionid"].value

    session_only_api = APIClient()
    session_only_api.cookies["sessionid"] = session_cookie
    assert session_only_api.get("/api/auth/profile/").status_code == 401

    jwt_client = APIClient()
    jwt_login = jwt_client.post("/api/auth/login/", payload, format="json")
    assert jwt_login.status_code == 200
    jwt_client.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_login.data['access']}")
    assert jwt_client.get("/api/auth/profile/").status_code == 200

    assert browser.post(reverse("core_auth:logout")).status_code == 403
    assert browser.post(
        reverse("core_auth:logout"), HTTP_X_CSRFTOKEN=csrf_token
    ).status_code == 302
