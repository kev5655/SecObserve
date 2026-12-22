from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("access_control", "0025_instance_permission_authorization_group"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="assessments_auto_approved",
            field=models.BooleanField(default=False),
        ),
    ]
