from django.db import migrations


def starter_week(apps, schema_editor):
    Challenge = apps.get_model("app_challenge", "Challenge")
    WeeklyReward = apps.get_model("app_challenge", "WeeklyReward")
    db = schema_editor.connection.alias
    prizes = [
        {"points": 0, "weight": 20}, {"points": 1, "weight": 30},
        {"points": 2, "weight": 25}, {"points": 3, "weight": 15},
        {"points": 5, "weight": 8}, {"points": 10, "weight": 2},
    ]
    rows = [
        ("wheel", "گردونه شانس", "گردونه رو بچرخون و شانست رو امتحان کن.", 0, {"prizes": prizes}),
        ("quiz", "سؤال امروز", "پاسخ درست را انتخاب کن.", 1, {
            "question": "برای دیدن سفارش‌های هدیه به کدام بخش مراجعه می‌کنید؟",
            "options": ["سفارش‌های هدیه", "گالری", "آموزش", "اعلان‌ها"], "correct": 0,
        }),
        ("box", "جعبه شانس آذر", "یکی از جعبه‌ها را انتخاب کن.", 0, {
            "boxes": 6, "prizes": [{"points": 0, "weight": 1}, {"points": 1, "weight": 1}],
        }),
        ("treasure", "گنج‌یابی", "در فرصت‌های باقی‌مانده، گنج مخفی را پیدا کن.", 5, {
            "tiles": [{"label": f"کارت {i}", "image": f"/assets/icons/gift_{2 + (i % 4)}.png"}
                      for i in range(1, 10)], "tries": 3,
        }),
        ("quiz", "سؤال هفته", "پاسخ درست را انتخاب کن.", 1, {
            "question": "کدام بخش برای دیدن مانده و گردش آذر است؟",
            "options": ["پشتیبانی", "تاریخچه امتیاز", "پروژه‌ها", "گالری"], "correct": 1,
        }),
        ("puzzle", "پازل محصولات آذر", "قطعه‌ها را جابه‌جا کن تا تصویر کامل شود.", 1, {
            "image": "/assets/logo_1.png", "seconds": 60,
        }),
        ("attendance", "قرار جمعه با آذران", "حضور امروزت را ثبت کن.", 1, {}),
    ]
    for weekday, (game, title, description, reward, config) in enumerate(rows):
        Challenge.objects.using(db).get_or_create(weekday=weekday, defaults={
            "game": game, "title": title, "description": description,
            "reward": reward, "config": config, "enabled": False,
        })
    WeeklyReward.objects.using(db).get_or_create(pk=1, defaults={"points": 20})


class Migration(migrations.Migration):
    dependencies = [("app_challenge", "0001_initial")]
    operations = [migrations.RunPython(starter_week, migrations.RunPython.noop)]