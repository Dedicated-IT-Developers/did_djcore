from django.apps import AppConfig


class DIDDJCoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "did_djcore"
    # Keep the existing migration/app label so projects can adopt the fork
    # without creating duplicate core tables.
    label = "django_project_core_settings"
    verbose_name = "DID-DJCore"

    def ready(self):
        from . import checks  # noqa: F401
