from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("app_setting", "0004_remove_slider_link_slider_paragraph_and_more")]

    operations = [
        migrations.AddField(
            model_name="slider",
            name="audience",
            field=models.CharField(
                choices=[("all", "همه کاربران"), ("seller", "فروشنده"), ("executive", "مجری")],
                default="all", max_length=16, verbose_name="ماهیت کاربر",
            ),
        ),
    ]
