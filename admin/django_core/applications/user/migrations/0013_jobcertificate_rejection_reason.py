from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("app_user", "0012_alter_favoriteanswer_user")]

    operations = [
        migrations.AddField(
            model_name="jobcertificate",
            name="rejection_reason",
            field=models.CharField(max_length=500, blank=True, default="", verbose_name="علت رد"),
        ),
    ]
