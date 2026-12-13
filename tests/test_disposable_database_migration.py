"""Opt-in migration tests for disposable local PostgreSQL and MySQL services.

These tests deliberately require an explicit disposable flag, a labeled
temporary Docker container, and reject non-local hosts. They create one
uniquely named database per test and drop only that database in a finally
block.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tarfile
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest


pytestmark = pytest.mark.integration


def _integration_enabled() -> bool:
    return os.getenv("DID_DJCORE_RUN_DB_INTEGRATION") == "1" and os.getenv(
        "DID_DJCORE_DISPOSABLE_DB_ACK"
    ) == "I-ACKNOWLEDGE-DISPOSABLE-DB"


def _url(name: str) -> str | None:
    value = os.getenv(name)
    if not value:
        return None
    parsed = urlsplit(value)
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail(f"{name} must point to localhost/127.0.0.1/::1 only")
    return value


def _require_disposable_container(kind: str) -> None:
    name = os.getenv(f"DID_DJCORE_DISPOSABLE_{kind.upper()}_CONTAINER")
    if not name:
        pytest.skip(
            f"set DID_DJCORE_DISPOSABLE_{kind.upper()}_CONTAINER to the labeled temporary container"
        )
    inspected = subprocess.run(
        ["docker", "inspect", "--format", "{{index .Config.Labels \"did-djcore.disposable\"}}", name],
        capture_output=True,
        text=True,
        check=False,
    )
    if inspected.returncode != 0 or inspected.stdout.strip() != "true":
        pytest.fail(
            f"refusing database test: {name!r} is not a running container labeled did-djcore.disposable=true"
        )


def _driver(kind: str):
    if kind == "postgres":
        try:
            import psycopg  # type: ignore

            return psycopg
        except ImportError:
            try:
                import psycopg2  # type: ignore

                return psycopg2
            except ImportError:
                pytest.skip("install psycopg[binary] or psycopg2 for PostgreSQL integration")
    try:
        import pymysql  # type: ignore

        return pymysql
    except ImportError:
        try:
            import MySQLdb  # type: ignore

            return MySQLdb
        except ImportError:
            pytest.skip("install PyMySQL or mysqlclient for MySQL integration")


def _database_name(kind: str) -> str:
    prefix = "did_djcore_pg_" if kind == "postgres" else "did_djcore_mysql_"
    return prefix + uuid.uuid4().hex[:12]


def _replace_database(url: str, database: str) -> str:
    parsed = urlsplit(url)
    return urlunsplit((parsed.scheme, parsed.netloc, "/" + database, parsed.query, parsed.fragment))


def _connect(kind: str, url: str):
    driver = _driver(kind)
    parsed = urlsplit(url)
    if kind == "postgres":
        if hasattr(driver, "connect"):
            return driver.connect(url)
    kwargs = {
        "host": parsed.hostname,
        "port": parsed.port,
        "user": parsed.username,
        "password": parsed.password,
        "database": parsed.path.lstrip("/") or None,
    }
    if kind == "postgres":
        return driver.connect(**{key: value for key, value in kwargs.items() if value is not None})
    return driver.connect(**{key: value for key, value in kwargs.items() if value is not None})


def _admin_url(kind: str, url: str) -> str:
    parsed = urlsplit(url)
    database = "postgres" if kind == "postgres" else ""
    return urlunsplit((parsed.scheme, parsed.netloc, "/" + database, parsed.query, parsed.fragment))


def _execute_admin(kind: str, url: str, statement: str) -> None:
    connection = _connect(kind, _admin_url(kind, url))
    try:
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute(statement)
    finally:
        connection.close()


def _quote_identifier(kind: str, value: str) -> str:
    if kind == "postgres":
        return '"' + value.replace('"', '""') + '"'
    return "`" + value.replace("`", "``") + "`"


def _create_database(kind: str, url: str, name: str) -> None:
    quoted = _quote_identifier(kind, name)
    _execute_admin(kind, url, f"CREATE DATABASE {quoted}")


def _drop_database(kind: str, url: str, name: str) -> None:
    quoted = _quote_identifier(kind, name)
    if kind == "postgres":
        statement = f"DROP DATABASE IF EXISTS {quoted} WITH (FORCE)"
    else:
        statement = f"DROP DATABASE IF EXISTS {quoted}"
    _execute_admin(kind, url, statement)


def _consumer_environment(package_root: Path, consumer_root: Path, url: str, *, current: bool) -> dict[str, str]:
    parsed = urlsplit(url)
    environment = os.environ.copy()
    environment.update(
        {
            "DJANGO_SETTINGS_MODULE": "config.settings",
            "DJANGO_ENV": "test",
            "SECRET_KEY": "disposable-db-migration-test-secret",
            "ALLOWED_HOSTS": "testserver,localhost",
            "CORE_ENABLE_API": "true",
            "CORE_ENABLE_REDIS": "false",
            "CORE_ENABLE_RATE_LIMITING": "false",
            "CORE_PUBLIC_ORIGIN": "http://testserver",
            "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
            "PYTHONPATH": os.pathsep.join((str(package_root), str(consumer_root))),
        }
    )
    if parsed.scheme.startswith("mysql"):
        # Django's MySQL backend imports MySQLdb. Keep the compatibility shim
        # inside the disposable consumer; it is removed with tmp_path.
        (consumer_root / "sitecustomize.py").write_text(
            "import pymysql; pymysql.install_as_MySQLdb()\n",
            encoding="utf-8",
        )
    if current:
        environment["DATABASE_URL"] = url
        for name in ("DB_ENGINE", "DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT"):
            environment.pop(name, None)
    else:
        environment.update(
            {
                "DB_ENGINE": (
                    "django.db.backends.postgresql"
                    if parsed.scheme.startswith("postgres")
                    else "django.db.backends.mysql"
                ),
                "DB_NAME": parsed.path.lstrip("/"),
                "DB_USER": parsed.username or "",
                "DB_PASSWORD": parsed.password or "",
                "DB_HOST": parsed.hostname or "",
                "DB_PORT": str(parsed.port or ""),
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


@pytest.mark.parametrize(
    ("kind", "url_name"),
    (("postgres", "DID_DJCORE_POSTGRES_ADMIN_URL"), ("mysql", "DID_DJCORE_MYSQL_ADMIN_URL")),
)
def test_old_consumer_upgrades_on_disposable_server_database(tmp_path, kind, url_name):
    if not _integration_enabled():
        pytest.skip("set DID_DJCORE_RUN_DB_INTEGRATION=1 and DID_DJCORE_DISPOSABLE_DB_ACK")
    admin_url = _url(url_name)
    if not admin_url:
        pytest.skip(f"set {url_name} for the disposable local service")
    target_url_name = url_name.replace("_ADMIN_URL", "_URL")
    target_template = _url(target_url_name) or admin_url
    database = _database_name(kind)
    target_url = _replace_database(target_template, database)
    repository = Path(__file__).resolve().parents[1]
    old_root = tmp_path / "old-package"
    consumer_root = tmp_path / "consumer"
    archive = tmp_path / "old-package.tar"

    _require_disposable_container(kind)
    _driver(kind)
    try:
        _create_database(kind, admin_url, database)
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
        old_sample = old_root / "did_djcore" / "guided_docs" / "examples" / "API-sample"
        shutil.copytree(old_sample, consumer_root)

        old_environment = _consumer_environment(old_root, consumer_root, target_url, current=False)
        migrated = _run_consumer(consumer_root, old_environment, "migrate", "--noinput")
        assert migrated.returncode == 0, migrated.stdout + migrated.stderr
        created = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import django; django.setup(); "
                    "from users.models import CustomUser; "
                    "from did_djcore.models import PendingActivation; "
                    "u=CustomUser.objects.create_user(email='db-upgrade@example.com', "
                    "password='A-long-test-password-123!', first_name='DB', last_name='Upgrade', is_active=True); "
                    "PendingActivation.objects.create(user=u); print(u.password)"
                ),
            ],
            cwd=consumer_root,
            env=old_environment,
            capture_output=True,
            text=True,
            check=False,
        )
        assert created.returncode == 0, created.stdout + created.stderr
        old_hash = created.stdout.strip().splitlines()[-1]

        current_environment = _consumer_environment(repository, consumer_root, target_url, current=True)
        upgraded = _run_consumer(consumer_root, current_environment, "migrate", "--noinput")
        assert upgraded.returncode == 0, upgraded.stdout + upgraded.stderr
        verified = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import json; import django; django.setup(); "
                    "from django.contrib.auth import authenticate, get_user_model; "
                    "from django.db import connection; "
                    "from django.db.migrations.recorder import MigrationRecorder; "
                    "from did_djcore.models import PendingActivation; "
                    "from django.test import Client; "
                    "u=get_user_model().objects.get(email='db-upgrade@example.com'); "
                    f"assert u.password == {old_hash!r}; "
                    "assert u.check_password('A-long-test-password-123!'); "
                    "assert authenticate(email=u.email, password='A-long-test-password-123!'); "
                    "assert connection.introspection.table_names(); "
                    "assert 'django_project_core_settings_apikey' in connection.introspection.table_names(); "
                    "assert ('django_project_core_settings', '0003_pendingactivation_requires_password_setup') in MigrationRecorder(connection).applied_migrations(); "
                    "assert PendingActivation.objects.get(user_id=u.pk).requires_password_setup is False; "
                    "r=Client().post('/api/auth/login/', data=json.dumps({'email':u.email,'password':'A-long-test-password-123!'}), content_type='application/json'); "
                    "assert r.status_code == 200, r.content; assert 'access' in r.json()"
                ),
            ],
            cwd=consumer_root,
            env=current_environment,
            capture_output=True,
            text=True,
            check=False,
        )
        assert verified.returncode == 0, verified.stdout + verified.stderr

        # Exercise the one-time invitation state under real row-locking
        # database semantics: two workers race to consume the same link.
        concurrent = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import django
django.setup()
from concurrent.futures import ThreadPoolExecutor
import logging
from threading import Barrier
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.test import RequestFactory
from did_djcore.auth.services import complete_initial_password_setup
from did_djcore.auth.tokens import make_initial_password_token
from did_djcore.models import PendingActivation

audit_records = []
class CaptureAudit(logging.Handler):
    def emit(self, record):
        audit_records.append(getattr(record, 'audit', {}))

audit_logger = logging.getLogger('core.security')
audit_logger.addHandler(CaptureAudit())
audit_logger.setLevel(logging.INFO)

user = get_user_model().objects.create_user(
    email='db-invitation-race@example.com', password=None,
    first_name='Concurrent', last_name='Invite', is_active=False,
)
user.set_unusable_password()
user.save(update_fields=['password'])
PendingActivation.objects.create(user=user, requires_password_setup=True)
uidb64, token = make_initial_password_token(user)
barrier = Barrier(2)

def complete_once(_):
    close_old_connections()
    try:
        barrier.wait(timeout=15)
        return complete_initial_password_setup(
            request=RequestFactory().post('/auth/invitation/set-password/'),
            uidb64=uidb64, token=token,
            password='A-valid-invited-password-456!',
        ) is not None
    finally:
        close_old_connections()

with ThreadPoolExecutor(max_workers=2) as pool:
    outcomes = list(pool.map(complete_once, range(2)))
assert outcomes.count(True) == 1, outcomes
user.refresh_from_db()
assert user.is_active and user.has_usable_password()
assert user.check_password('A-valid-invited-password-456!')
assert not PendingActivation.objects.filter(user=user).exists()
success_events = [
    event for event in audit_records
    if event.get('event') == 'initial_password_setup_completed'
]
assert len(success_events) == 1, audit_records
assert success_events[0].get('user_id') == user.pk, success_events
print('one-time invitation concurrency passed:', outcomes)
print('user, invitation, password, and audit state are consistent')
""",
            ],
            cwd=consumer_root,
            env=current_environment,
            capture_output=True,
            text=True,
            check=False,
        )
        assert concurrent.returncode == 0, concurrent.stdout + concurrent.stderr
    finally:
        _drop_database(kind, admin_url, database)
