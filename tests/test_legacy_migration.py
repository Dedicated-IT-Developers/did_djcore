from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connections

from did_djcore.models import PendingActivation


pytestmark = pytest.mark.django_db(transaction=True)


def test_legacy_package_database_migrates_to_current_schema(tmp_path, django_db_blocker):
    """Migrate a disposable database from the legacy package schema to HEAD."""
    database = tmp_path / "legacy-package.sqlite3"
    default_database = connections["default"].settings_dict
    legacy_settings = {
        **default_database,
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": str(database),
    }
    User = get_user_model()
    with django_db_blocker.unblock():
        connections.databases["legacy"] = legacy_settings
        connections["legacy"].close()
        # 0001 is the schema shipped by the old package; it preserves the
        # package app label used by existing consumer databases.
        call_command(
            "migrate",
            "django_project_core_settings",
            "0001",
            database="legacy",
            verbosity=0,
        )
        user = User.objects.using("legacy").create(
            email="legacy@example.com",
            password="not-a-real-hash",
            first_name="Legacy",
            last_name="User",
            is_active=False,
        )
        PendingActivation.objects.using("legacy").create(user_id=user.pk)
        call_command("migrate", database="legacy", verbosity=0)
        assert PendingActivation.objects.using("legacy").filter(user_id=user.pk).exists()
        assert "django_project_core_settings_apikey" in connections["legacy"].introspection.table_names()
        assert "django_project_core_settings" in {
            migration[0]
            for migration in connections["legacy"].cursor().execute(
                "SELECT app FROM django_migrations"
            ).fetchall()
        }
        connections["legacy"].close()
        connections.databases.pop("legacy", None)
