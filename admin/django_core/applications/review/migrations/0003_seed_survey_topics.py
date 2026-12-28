from pathlib import Path

from django.core.files import File
from django.db import migrations


def seed_topics(apps, schema_editor):
    Topic = apps.get_model("app_review", "ReviewTopic")
    Question = apps.get_model("app_review", "ReviewQuestion")
    # Keep the original survey content and illustrations together with this migration.
    from applications.review.seed_content import TOPICS
    assets = Path(__file__).resolve().parent.parent / "assets"
    for index, (title, questions) in enumerate(TOPICS):
        topic = Topic.objects.create(title=title, position=index, is_active=True)
        with (assets / f"topic-{index + 1}.png").open("rb") as image:
            topic.image.save(f"topic-{index + 1}.png", File(image), save=True)
        offset = 0
        if index == 5:
            bill = Question.objects.create(topic_id=topic.pk, question="آیا در باشگاه مشتریان آذر فاکتور ثبت می‌کنید؟",
                kind="choice", options=["بله", "خیر"], position=0, is_active=True)
            Question.objects.create(topic_id=topic.pk, question="دلیل اصلی ثبت نکردن فاکتور چیست؟",
                kind="choice", options=["اطلاع ندارم", "روش ثبت را نمی‌دانم", "مشغله دارم", "نیازی ندارم",
                "ارزش فعالیت ندارد", "نگران مالیات فاکتور هستم"], position=1, is_active=True,
                depends_on_id=bill.pk, condition_value="1")
            offset = 2
        for position, question in enumerate(questions, start=offset):
            Question.objects.create(topic_id=topic.pk, question=question, kind="rating", options=[],
                                    position=position, is_active=True)


class Migration(migrations.Migration):
    dependencies = [("app_review", "0002_reviewtopic_alter_reviewquestion_options_and_more")]
    operations = [migrations.RunPython(seed_topics, migrations.RunPython.noop)]
