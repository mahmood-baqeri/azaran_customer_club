from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("app_user", "0013_jobcertificate_rejection_reason")]
    operations = [
        migrations.CreateModel(
            name="MemberNote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("text", models.CharField(max_length=1000)),
                ("user", models.OneToOneField(on_delete=models.CASCADE, related_name="panel_note", to="app_user.user")),
            ],
        )
    ]
