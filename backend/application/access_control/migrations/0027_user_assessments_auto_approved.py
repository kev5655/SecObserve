from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("access_control", "0026_api_token_multiple_created_last_used"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="assessments_auto_approved",
            field=models.BooleanField(db_default=False, default=False),
        ),
    ]
