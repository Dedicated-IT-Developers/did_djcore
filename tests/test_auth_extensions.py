import pytest
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.exceptions import ValidationError, ImproperlyConfigured
from django.db import IntegrityError, transaction
from django.test import Client, RequestFactory, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from did_djcore.auth.extensions import RegistrationFields
from did_djcore.auth.services import register_user, change_password, confirm_password_reset, send_initial_password_setup, complete_initial_password_setup
from did_djcore.auth.tokens import make_initial_password_token

pytestmark = pytest.mark.django_db
PASSWORD = 'An-original-long-password-248!'
NEW_PASSWORD = 'Another-long-new-password-782!'


class ExtraFields(RegistrationFields):
    nickname = forms.CharField(max_length=30)

    def clean_nickname(self):
        value = self.cleaned_data['nickname']
        if value == 'bad':
            raise ValidationError('identity validation failed')
        return value

    def save_profile(self, *, user):
        user.first_name = self.cleaned_data['nickname']
        user.save(update_fields=['first_name'])


class BrokenFields(ExtraFields):
    def save_profile(self, *, user):
        raise IntegrityError('private database detail')


class PrivilegeFields(RegistrationFields):
    is_staff = forms.BooleanField()
    user_fields = ('is_staff',)


def registration(**extra):
    return register_user(request=RequestFactory().post('/'), email='new@example.test', password=PASSWORD,
                         first_name='New', last_name='User', **extra)


def make_user():
    return get_user_model().objects.create_user(email='person@example.test', password=PASSWORD, is_active=True)


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


@override_settings(CORE_REGISTRATION_FORM=ExtraFields)
def test_registration_extension_validation_and_defaults():
    with pytest.raises(ValidationError):
        registration(registration_fields={'nickname': 'bad'})
    assert not get_user_model().objects.exists()
    user = registration(registration_fields={'nickname': 'Accepted'})
    assert user.first_name == 'Accepted'
    assert not user.is_staff and not user.is_superuser and not user.is_active
    assert registration(registration_fields={'nickname': 'Other'}) is None


@override_settings(CORE_REGISTRATION_FORM=ExtraFields)
@pytest.mark.parametrize('field', ['is_staff', 'is_superuser', 'role', 'tenant_id', 'password'])
def test_submitted_privileges_rejected(field):
    with pytest.raises(ValidationError):
        registration(registration_fields={'nickname': 'Fine', field: True})
    assert not get_user_model().objects.exists()


@override_settings(CORE_REGISTRATION_FORM=PrivilegeFields)
def test_protected_schema_rejected():
    with pytest.raises(ImproperlyConfigured):
        registration(registration_fields={'is_staff': True})


@override_settings(CORE_REGISTRATION_FORM=BrokenFields)
def test_profile_conflict_rolls_back_account_and_pending_state():
    from did_djcore.models import PendingActivation
    with pytest.raises(ValidationError, match='Registration could not'):
        registration(registration_fields={'nickname': 'Fine'})
    assert not get_user_model().objects.exists()
    assert not PendingActivation.objects.exists()


@override_settings(CORE_REGISTRATION_FORM=ExtraFields)
@pytest.mark.parametrize('api', [False, True])
def test_registration_session_api(api):
    data = {'email': 'new@example.test', 'first_name': 'New', 'last_name': 'User'}
    if api:
        response = Client().post('/api/auth/register/', {**data, 'password': PASSWORD, 'registration_fields': {'nickname': 'Alias'}}, content_type='application/json')
        assert response.status_code == 201
    else:
        response = Client().post('/auth/register/', {**data, 'password1': PASSWORD, 'password2': PASSWORD, 'registration-nickname': 'Alias'})
        assert response.status_code == 302
    assert get_user_model().objects.get().first_name == 'Alias'


def flag_update(event):
    get_user_model().objects.using(event.database).filter(pk=event.user_id).update(first_name='cleared')


def broken_hook(event):
    flag_update(event)
    raise RuntimeError('secret-password-token-never-log')


@pytest.mark.parametrize('operation', ['change', 'reset', 'setup'])
def test_completion_operations(operation, django_capture_on_commit_callbacks):
    user = make_user()
    seen = []
    if operation == 'setup':
        user.is_active = False
        user.set_unusable_password()
        user.save()
        send_initial_password_setup(request=None, user=user)
        uid, token = make_initial_password_token(user)
    with override_settings(CORE_PASSWORD_TRANSACTION_HOOKS=[flag_update], CORE_PASSWORD_COMMIT_HOOKS=[seen.append]):
        with django_capture_on_commit_callbacks(execute=True):
            if operation == 'change':
                change_password(request=None, user=user, password=NEW_PASSWORD)
            elif operation == 'reset':
                confirm_password_reset(request=None, uidb64=urlsafe_base64_encode(force_bytes(user.pk)), token=default_token_generator.make_token(user), password=NEW_PASSWORD)
            else:
                assert complete_initial_password_setup(request=None, uidb64=uid, token=token, password=NEW_PASSWORD)
                assert complete_initial_password_setup(request=None, uidb64=uid, token=token, password=NEW_PASSWORD) is None
            assert not seen
    user.refresh_from_db()
    assert user.first_name == 'cleared' and user.check_password(NEW_PASSWORD)
    assert len(seen) == 1 and seen[0].operation == operation
    assert set(vars(seen[0])) == {'event_id', 'user_id', 'operation', 'database'}


def test_transactional_hook_failure_rolls_back_and_is_redacted():
    user = make_user()
    with override_settings(CORE_PASSWORD_TRANSACTION_HOOKS=[broken_hook]):
        with pytest.raises(ValidationError) as exc:
            change_password(request=None, user=user, password=NEW_PASSWORD)
    assert 'secret-password-token' not in str(exc.value)
    user.refresh_from_db()
    assert user.check_password(PASSWORD) and user.first_name != 'cleared'


def test_invalid_password_does_not_call_hooks():
    user = make_user()
    seen = []
    with override_settings(CORE_PASSWORD_TRANSACTION_HOOKS=[seen.append]):
        with pytest.raises(ValidationError):
            change_password(request=None, user=user, password='1')
    assert not seen


def test_outer_rollback_discards_notifications(django_capture_on_commit_callbacks):
    user = make_user()
    seen = []
    with override_settings(CORE_PASSWORD_COMMIT_HOOKS=[seen.append]):
        with django_capture_on_commit_callbacks(execute=True):
            with pytest.raises(RuntimeError):
                with transaction.atomic():
                    change_password(request=None, user=user, password=NEW_PASSWORD)
                    raise RuntimeError('rollback')
    user.refresh_from_db()
    assert not seen and user.check_password(PASSWORD)


def test_notification_failure_does_not_expose_exception_or_stop_later_handler(django_capture_on_commit_callbacks, caplog):
    def failure(event):
        raise ValueError('secret-password-token-never-log')
    seen = []
    user = make_user()
    with override_settings(CORE_PASSWORD_COMMIT_HOOKS=[failure, seen.append]):
        with django_capture_on_commit_callbacks(execute=True):
            change_password(request=None, user=user, password=NEW_PASSWORD)
    assert len(seen) == 1
    assert 'secret-password-token' not in caplog.text
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)

def test_username_mode_with_real_compatible_model():
    import os
    import subprocess
    import sys
    from pathlib import Path
    env = os.environ.copy()
    env.pop("DJANGO_SETTINGS_MODULE", None)
    env.update(AUTH_USER_MODEL="auth.User", CORE_ENABLE_API="true", DJANGO_ENV="test")
    subprocess.run([sys.executable, "-m", "tests.username_consumer"], env=env,
                   cwd=Path(__file__).resolve().parents[1], check=True, capture_output=True, text=True)


def test_identifier_mode_incompatible_model_and_default_email_only():
    from did_djcore.auth.backends import EmailBackend
    from did_djcore.auth.forms import LoginForm
    assert not LoginForm({'email': 'username', 'password': PASSWORD}).is_valid()
    with override_settings(CORE_AUTH_LOGIN_MODE='email_or_username'):
        with pytest.raises(ImproperlyConfigured, match='concrete username'):
            EmailBackend().authenticate(None, email='username', password=PASSWORD)


@pytest.mark.parametrize('api', [False, True])
def test_password_change_hooks_through_views(api):
    user = make_user()
    client = Client()
    with override_settings(CORE_PASSWORD_TRANSACTION_HOOKS=[flag_update]):
        if api:
            tokens = client.post('/api/auth/login/', {'email': user.email, 'password': PASSWORD}, content_type='application/json').json()
            response = client.post('/api/auth/change-password/', {'current_password': PASSWORD, 'new_password': NEW_PASSWORD}, content_type='application/json', HTTP_AUTHORIZATION='Bearer '+tokens['access'])
            assert response.status_code == 200
        else:
            client.force_login(user)
            response = client.post('/auth/change-password/', {'current_password': PASSWORD, 'new_password': NEW_PASSWORD, 'confirm_password': NEW_PASSWORD})
            assert response.status_code == 302
    user.refresh_from_db()
    assert user.first_name == 'cleared'

@pytest.mark.parametrize('api', [False, True])
@pytest.mark.parametrize('operation', ['change', 'reset', 'setup'])
def test_hook_failures_in_all_views_roll_back(api, operation):
    from django.urls import reverse
    from did_djcore.models import PendingActivation
    user = make_user()
    client = Client()
    namespace = 'core_api' if api else 'core_auth'
    kwargs = {}
    headers = {}
    data = {'password': NEW_PASSWORD} if api else {'new_password': NEW_PASSWORD, 'confirm_password': NEW_PASSWORD}
    if operation == 'change':
        route = 'change_password'
        data = {'current_password': PASSWORD, 'new_password': NEW_PASSWORD, 'confirm_password': NEW_PASSWORD}
        if api:
            token = client.post('/api/auth/login/', {'email': user.email, 'password': PASSWORD}, content_type='application/json').json()['access']
            headers['HTTP_AUTHORIZATION'] = 'Bearer ' + token
        else:
            client.force_login(user)
    else:
        route = 'password_reset_confirm' if operation == 'reset' else 'initial_password_setup'
        if operation == 'setup':
            user.is_active = False
            user.set_unusable_password()
            user.save()
            send_initial_password_setup(request=None, user=user)
            uid, token = make_initial_password_token(user)
        else:
            uid, token = urlsafe_base64_encode(force_bytes(user.pk)), default_token_generator.make_token(user)
        kwargs = {'uidb64': uid, 'token': token}
    original_hash = user.password
    with override_settings(CORE_PASSWORD_TRANSACTION_HOOKS=[broken_hook]):
        response = client.post(reverse(namespace + ':' + route, kwargs=kwargs), data,
                               content_type='application/json' if api else 'application/x-www-form-urlencoded', **headers) if api else client.post(reverse(namespace + ':' + route, kwargs=kwargs), data)
    assert response.status_code in (200, 400)
    assert 'secret-password-token-never-log' not in response.content.decode()
    user.refresh_from_db()
    assert user.password == original_hash and user.first_name != 'cleared'
    if operation == 'setup':
        assert not user.is_active
        assert PendingActivation.objects.filter(user=user, requires_password_setup=True).exists()
        assert complete_initial_password_setup(request=None, uidb64=uid, token=token, password=NEW_PASSWORD)


def test_html_extension_constructor_receives_only_extra_fields():
    observed = []

    class InspectFields(ExtraFields):
        def __init__(self, *args, **kwargs):
            observed.append(kwargs.get('data'))
            super().__init__(*args, **kwargs)

    with override_settings(CORE_REGISTRATION_FORM=InspectFields):
        response = Client().post('/auth/register/', {'email': 'new@example.test', 'first_name': 'N', 'last_name': 'U', 'password1': PASSWORD, 'password2': PASSWORD, 'registration-nickname': 'Alias'})
    assert response.status_code == 302
    assert all(PASSWORD not in str(data) for data in observed)
    assert all(not data or set(data) <= {'registration-nickname', 'nickname'} for data in observed)


@pytest.mark.parametrize('payload', [[], '', False, 3])
@override_settings(CORE_REGISTRATION_FORM=ExtraFields)
def test_registration_json_requires_object(payload):
    with pytest.raises(ValidationError, match='object'):
        registration(registration_fields=payload)


def test_nondefault_database_rejected_before_password_write(monkeypatch):
    from did_djcore.auth import extensions
    user = make_user()
    original = user.password
    monkeypatch.setattr(extensions.router, 'db_for_write', lambda *args, **kwargs: 'other')
    with override_settings(CORE_PASSWORD_TRANSACTION_HOOKS=[flag_update]):
        with pytest.raises(ImproperlyConfigured, match='default database'):
            change_password(request=None, user=user, password=NEW_PASSWORD)
    assert user.password == original


def test_hook_configuration_diagnostic_is_redacted():
    from did_djcore.checks import auth_extension_checks
    with override_settings(CORE_PASSWORD_TRANSACTION_HOOKS=['missing.secret_value']):
        checks = auth_extension_checks(None)
    assert checks[0].id == 'core.E026'
    assert 'secret_value' not in str(checks)


def test_identifier_backend_fallback_refused():
    from did_djcore.auth.backends import EmailBackend
    with override_settings(CORE_AUTH_LOGIN_MODE='email_or_username', AUTHENTICATION_BACKENDS=['did_djcore.auth.backends.EmailBackend', 'django.contrib.auth.backends.ModelBackend']):
        with pytest.raises(ImproperlyConfigured, match='alone'):
            EmailBackend().authenticate(None, email='alias', password=PASSWORD)

@pytest.mark.parametrize('api', [False, True])
def test_identifier_endpoints_reject_backend_before_package(api):
    with override_settings(CORE_AUTH_LOGIN_MODE='email_or_username', AUTHENTICATION_BACKENDS=['django.contrib.auth.backends.ModelBackend', 'did_djcore.auth.backends.EmailBackend']):
        with pytest.raises(ImproperlyConfigured, match='alone'):
            if api:
                Client().post('/api/auth/login/', {'email': 'person@example.test', 'password': PASSWORD}, content_type='application/json')
            else:
                Client().post('/auth/login/', {'email': 'person@example.test', 'password': PASSWORD})


@pytest.mark.parametrize('api', [False, True])
def test_disabled_registration_does_not_load_extension(api):
    from django.conf import settings
    from copy import deepcopy
    config = deepcopy(settings.CORE_CONFIG)
    config['CORE']['AUTH_PUBLIC_REGISTRATION_ENABLED'] = False
    with override_settings(CORE_CONFIG=config, CORE_REGISTRATION_FORM='invalid.extension'):
        response = Client().post('/api/auth/register/' if api else '/auth/register/', {})
    assert response.status_code == 404
