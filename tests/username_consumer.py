"""Disposable in-memory consumer with Django's username model (run in subprocess)."""
from django.conf import settings
from did_djcore.settings.builder import build_settings

values = build_settings()
values.update(DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}, ROOT_URLCONF='tests.urls', CORE_AUTH_LOGIN_MODE='email_or_username', PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'], ALLOWED_HOSTS=['testserver'])
settings.configure(**values)
import django  # noqa: E402
django.setup()
from django.core.management import call_command  # noqa: E402
from django.contrib.auth.models import User  # noqa: E402
from django.test import Client, override_settings  # noqa: E402
from django import forms  # noqa: E402
from django.core.exceptions import ValidationError  # noqa: E402
from did_djcore.auth.backends import EmailBackend  # noqa: E402
from did_djcore.auth.extensions import RegistrationFields  # noqa: E402
from did_djcore.auth.services import register_user  # noqa: E402
call_command('migrate', verbosity=0)
password = 'Long-valid-password-824!'
user = User.objects.create_user(username='Learner', email='person@example.test', password=password)
backend = EmailBackend()
assert backend.authenticate(None, email=' learner ', password=password).pk == user.pk
assert backend.authenticate(None, email='PERSON@example.test', password=password).pk == user.pk
assert Client().post('/auth/login/', {'email': 'Learner', 'password': password}).status_code == 302
assert Client().post('/api/auth/login/', {'email': 'Learner', 'password': password}, content_type='application/json').status_code == 200
other = User.objects.create_user(username='person@example.test', email='second@example.test', password=password)
assert backend.authenticate(None, email='person@example.test', password=password) is None
other.delete()
user.is_active = False
user.save()
assert backend.authenticate(None, email='learner', password=password) is None


class UsernameFields(RegistrationFields):
    username = forms.CharField(max_length=150)
    user_fields = ('username',)


with override_settings(CORE_REGISTRATION_FORM=UsernameFields):
    created = register_user(request=None, email='new@example.test', password=password, first_name='New', last_name='User', registration_fields={'username': 'NewUser'})
    assert created.username == 'NewUser'
    try:
        register_user(request=None, email='different@example.test', password=password, first_name='New', last_name='User', registration_fields={'username': 'NewUser'})
    except ValidationError:
        pass
    else:
        raise AssertionError('Unique username conflict was not handled')
    assert not User.objects.filter(email='different@example.test').exists()
