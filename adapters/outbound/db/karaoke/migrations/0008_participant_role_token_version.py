import uuid

from django.conf import settings
from django.db import migrations, models


def copy_admin_flag_to_role(apps, schema_editor):
    """Accounts that already had the admin flag get the admin role too."""
    participant_model = apps.get_model("karaoke", "ParticipantModel")
    user_model = apps.get_model(settings.AUTH_USER_MODEL)
    usernames = user_model.objects.filter(is_staff=True).values_list("username", flat=True)
    admin_ids = []
    for username in usernames:
        try:
            admin_ids.append(uuid.UUID(username))
        except ValueError:
            continue  # a superuser with a plain username has no participant row
    participant_model.objects.filter(id__in=admin_ids).update(role="admin")


class Migration(migrations.Migration):
    dependencies = [
        ("karaoke", "0007_verification"),
    ]

    operations = [
        migrations.AddField(
            model_name="participantmodel",
            name="role",
            field=models.CharField(
                choices=[("admin", "Admin"), ("participant", "Participant"), ("guest", "Guest")],
                default="participant",
                max_length=16,
            ),
        ),
        migrations.AddField(
            model_name="participantmodel",
            name="token_version",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.RunPython(copy_admin_flag_to_role, migrations.RunPython.noop),
    ]
