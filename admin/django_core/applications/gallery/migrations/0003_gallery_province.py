from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("app_gallery", "0002_alter_gallery_user"),
        ("app_setting", "0003_province_city"),
    ]

    operations = [
        migrations.AddField(
            model_name="gallery",
            name="province",
            field=models.ForeignKey(
                to="app_setting.province", on_delete=django.db.models.deletion.SET_NULL,
                null=True, blank=True, related_name="gallery_posts", verbose_name="استان",
            ),
        ),
    ]
