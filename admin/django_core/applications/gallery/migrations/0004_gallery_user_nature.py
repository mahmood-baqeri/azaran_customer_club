from django.conf import settings
from django.db import migrations, models
from django.db.models import OuterRef, Subquery


def populate_nature(apps, schema_editor):
    Gallery = apps.get_model("app_gallery", "Gallery")
    app_label, model_name = settings.AUTH_USER_MODEL.split(".")
    User = apps.get_model(app_label, model_name)
    nature = User.objects.using(schema_editor.connection.alias).filter(
        pk=OuterRef("user_id"),
    ).values("nature")[:1]
    Gallery.objects.using(schema_editor.connection.alias).update(user_nature=Subquery(nature))


class Migration(migrations.Migration):
    dependencies = [
        ("app_gallery", "0003_gallery_province"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AddField(
            model_name="gallery", name="user_nature",
            field=models.CharField(max_length=16, null=True, verbose_name="ماهیت کاربر"),
        ),
        migrations.RunPython(populate_nature, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="gallery", name="user_nature",
            field=models.CharField(
                max_length=16, default="user", verbose_name="ماهیت کاربر",
                choices=[("user", "کاربر عادی"), ("manager", "مدیر"),
                         ("seller", "فروشنده"), ("executive", "مجری")],
            ),
        ),
        migrations.AddIndex(
            model_name="gallery",
            index=models.Index(fields=["user_nature", "status", "-created_at"], name="gallery_nature_status_idx"),
        ),
    ]
