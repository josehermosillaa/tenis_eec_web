from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tenis", "0003_division_estado")]

    operations = [
        migrations.AddField(
            model_name="jugador",
            name="foto_cloudinary",
            field=models.CharField(blank=True, default="", editable=False, max_length=160),
        ),
    ]
