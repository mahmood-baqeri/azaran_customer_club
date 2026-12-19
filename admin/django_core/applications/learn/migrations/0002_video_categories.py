from django.core.validators import FileExtensionValidator
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("app_learn", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="LearnCategory",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=100, unique=True, verbose_name="عنوان")),
                ("is_active", models.BooleanField(default=True, verbose_name="فعال")),
            ],
            options={"ordering": ["title"], "verbose_name": "دستهٔ آموزش", "verbose_name_plural": "دسته‌های آموزش"},
        ),
        migrations.AddField(
            model_name="learn", name="category",
            field=models.ForeignKey(
                to="app_learn.learncategory", on_delete=django.db.models.deletion.PROTECT,
                related_name="videos", null=True, blank=True, verbose_name="دسته",
            ),
        ),
        migrations.AddField(
            model_name="learn", name="video",
            field=models.FileField(
                upload_to="learn/videos/%Y/%m/", blank=True,
                validators=[FileExtensionValidator(["mp4", "webm"])], verbose_name="فایل ویدیو",
            ),
        ),
    ]
