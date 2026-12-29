from django.db import migrations


def ensure_review_rules(apps, schema_editor):
    rules = apps.get_model("app_score", "ScoreRule").objects.using(schema_editor.connection.alias)
    for code in ("PROJECT", "PROJECT_PARTICIPATION", "INVOICE"):
        rules.get_or_create(
            code=code,
            defaults={"requires_reference": True, "requires_approval": True, "default_amount": 0},
        )


class Migration(migrations.Migration):
    dependencies = [("app_score", "0004_alter_scorerule_code_and_more")]
    operations = [migrations.RunPython(ensure_review_rules, migrations.RunPython.noop)]
