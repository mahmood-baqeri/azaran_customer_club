from django.db import migrations


def seed_feedback(apps, schema_editor):
    Topic = apps.get_model("app_review", "ReviewTopic")
    topic = Topic.objects.filter(title="ارتباط و پشتیبانی بازار", position=6).order_by("-pk").first()
    if topic and not topic.feedback_fields:
        topic.feedback_fields = ["تجربهٔ حضور در رویدادها", "دیدگاه پایانی"]
        topic.save(update_fields=["feedback_fields"])


class Migration(migrations.Migration):
    dependencies = [("app_review", "0004_reviewanswer_admin_note_reviewsubmission_feedback_and_more")]
    operations = [migrations.RunPython(seed_feedback, migrations.RunPython.noop)]
