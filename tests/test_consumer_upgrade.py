from __future__ import annotations

import os
import json
import shutil
import subprocess
import sys
import tarfile

import pytest
from pathlib import Path


def _consumer_environment(package_root: Path, consumer_root: Path, database: Path) -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "DJANGO_SETTINGS_MODULE": "config.settings",
            "DJANGO_ENV": "test",
            "SECRET_KEY": "disposable-consumer-upgrade-secret",
            "ALLOWED_HOSTS": "testserver,localhost",
            "CORE_ENABLE_API": "true",
            "CORE_ENABLE_REDIS": "false",
            "CORE_ENABLE_RATE_LIMITING": "false",
            "CORE_PUBLIC_ORIGIN": "http://testserver",
            "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
            "DB_ENGINE": "django.db.backends.sqlite3",
            "DB_NAME": str(database),
            "PYTHONPATH": os.pathsep.join((str(package_root), str(consumer_root))),
        }
    )
    return environment


def _run_consumer(consumer_root: Path, environment: dict[str, str], *arguments: str):
    return subprocess.run(
        [sys.executable, "manage.py", *arguments],
        cwd=consumer_root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_consumer_project_upgrades_from_old_package_and_preserves_auth(tmp_path):
    """Exercise an old bundled consumer project, then upgrade its package in place."""
    repository = Path(__file__).resolve().parents[1]
    if not (repository / ".git").exists():
        pytest.skip("Git-baseline upgrade rehearsal requires a checkout; sdist deliberately excludes Git history")
    old_root = tmp_path / "old-package"
    archive = tmp_path / "old-package.tar"
    with archive.open("wb") as stream:
        subprocess.run(
            ["git", "archive", "--format=tar", "origin/main"],
            cwd=repository,
            stdout=stream,
            check=True,
        )
    old_root.mkdir()
    with tarfile.open(archive) as package_archive:
        package_archive.extractall(old_root, filter="data")

    old_package_root = old_root / "did_djcore"
    old_sample = old_package_root / "guided_docs" / "examples" / "API-sample"
    consumer_root = tmp_path / "consumer"
    shutil.copytree(old_sample, consumer_root)
    database = tmp_path / "consumer.sqlite3"

    old_environment = _consumer_environment(old_root, consumer_root, database)
    migrated = _run_consumer(consumer_root, old_environment, "migrate", "--noinput")
    assert migrated.returncode == 0, migrated.stdout + migrated.stderr

    create_user = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import django; django.setup(); "
                "import json; from users.models import CustomUser; "
                "from did_djcore.models import PendingActivation; "
                "user = CustomUser.objects.create_user(email='upgrade@example.com', "
                "password='A-long-test-password-123!', first_name='Upgrade', "
                "last_name='User', is_active=True); "
                "pending_user = CustomUser.objects.create_user(email='pending@example.com', "
                "password='A-long-test-password-456!', first_name='Pending', "
                "last_name='User', is_active=False); "
                "PendingActivation.objects.create(user=pending_user); "
                "print(json.dumps({'password': user.password, 'pending_password': pending_user.password}))"
            ),
        ],
        cwd=consumer_root,
        env=old_environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert create_user.returncode == 0, create_user.stdout + create_user.stderr
    old_user_state = json.loads(create_user.stdout.strip().splitlines()[-1])

    current_environment = _consumer_environment(repository, consumer_root, database)
    upgraded = _run_consumer(consumer_root, current_environment, "migrate", "--noinput")
    assert upgraded.returncode == 0, upgraded.stdout + upgraded.stderr

    verify = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import json; import django; django.setup(); "
                "from django.contrib.auth import authenticate, get_user_model; "
                "from django.db import connection; "
                "from django.db.migrations.recorder import MigrationRecorder; "
                "from django.test import Client; "
                "from did_djcore.models import PendingActivation; "
                "user = get_user_model().objects.get(email='upgrade@example.com'); "
                "assert user.password == "
                + repr(old_user_state["password"])
                + "; assert user.check_password('A-long-test-password-123!'); "
                "pending_user = get_user_model().objects.get(email='pending@example.com'); "
                "assert pending_user.password == "
                + repr(old_user_state["pending_password"])
                + "; assert pending_user.check_password('A-long-test-password-456!'); "
                "pending_activation = PendingActivation.objects.get(user=pending_user); "
                "assert pending_activation.requires_password_setup is False; "
                "assert authenticate(email=user.email, password='A-long-test-password-123!'); "
                "tables = connection.introspection.table_names(); "
                "assert 'django_project_core_settings_apikey' in tables; "
                "assert ('django_project_core_settings', '0003_pendingactivation_requires_password_setup') in "
                "MigrationRecorder(connection).applied_migrations(); "
                "response = Client().post('/api/auth/login/', "
                "data=json.dumps({'email': user.email, 'password': 'A-long-test-password-123!'}), "
                "content_type='application/json'); "
                "assert response.status_code == 200, response.content; "
                "assert 'access' in response.json()"
            ),
        ],
        cwd=consumer_root,
        env=current_environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert verify.returncode == 0, verify.stdout + verify.stderr
