from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("karaoke", "0011_guests"),
    ]

    operations = [
        migrations.AlterField(
            model_name="participationmodel",
            name="response_id",
            field=models.CharField(blank=True, default="", max_length=128),
        ),
    ]
