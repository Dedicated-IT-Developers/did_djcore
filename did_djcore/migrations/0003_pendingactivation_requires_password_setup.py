from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("django_project_core_settings", "0002_apikey"),
    ]

    operations = [
        migrations.AddField(
            model_name="pendingactivation",
            name="requires_password_setup",
            field=models.BooleanField(default=False),
        ),
    ]
