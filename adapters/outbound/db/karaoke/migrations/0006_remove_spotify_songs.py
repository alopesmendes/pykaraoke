from django.db import migrations, models


def delete_spotify_songs(apps, schema_editor):
    """Spotify is gone for good. Deleting a song also deletes its duet requests (cascade)."""
    apps.get_model("karaoke", "SongModel").objects.filter(provider="spotify").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("karaoke", "0005_playlist"),
    ]

    operations = [
        # No way back: the deleted songs cannot be restored.
        migrations.RunPython(delete_spotify_songs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="songmodel",
            name="provider",
            field=models.CharField(choices=[("youtube", "YouTube")], max_length=16),
        ),
    ]
