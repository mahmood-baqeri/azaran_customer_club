from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Challenge(models.Model):
    class Day(models.IntegerChoices):
        SATURDAY = 0, "شنبه"
        SUNDAY = 1, "یکشنبه"
        MONDAY = 2, "دوشنبه"
        TUESDAY = 3, "سه‌شنبه"
        WEDNESDAY = 4, "چهارشنبه"
        THURSDAY = 5, "پنجشنبه"
        FRIDAY = 6, "جمعه"

    class Game(models.TextChoices):
        WHEEL = "wheel", "گردونه"
        QUIZ = "quiz", "سؤال"
        BOX = "box", "جعبه شانس"
        TREASURE = "treasure", "گنج‌یابی"
        PUZZLE = "puzzle", "پازل"
        ATTENDANCE = "attendance", "حضور"

    weekday = models.PositiveSmallIntegerField(choices=Day, unique=True, verbose_name="روز هفته")
    game = models.CharField(max_length=16, choices=Game, verbose_name="نوع بازی")
    title = models.CharField(max_length=100, verbose_name="عنوان")
    description = models.CharField(max_length=350, blank=True, verbose_name="توضیح")
    reward = models.PositiveSmallIntegerField(default=1, verbose_name="امتیاز موفقیت")
    config = models.JSONField(default=dict, blank=True, verbose_name="تنظیمات بازی")
    enabled = models.BooleanField(default=False, verbose_name="فعال")

    class Meta:
        db_table = "challenge_challenge"
        ordering = ["weekday"]
        verbose_name = "چالش روز"
        verbose_name_plural = "چالش‌های هفته"

    def __str__(self):
        return f"{self.get_weekday_display()} · {self.title}"

    def clean(self):
        super().clean()
        from .games import validate_config

        try:
            validate_config(self.game, self.config)
        except (ValueError, ValidationError) as error:
            raise ValidationError(str(error)) from error


class WeeklyReward(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    points = models.PositiveSmallIntegerField(default=20, verbose_name="پاداش هفت روز متوالی")

    class Meta:
        db_table = "challenge_reward"
        verbose_name = "پاداش هفته"
        verbose_name_plural = "پاداش هفته"


class Progress(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    last_day = models.DateField(null=True)
    streak = models.PositiveSmallIntegerField(default=0)
    
    class Meta:
        db_table = "challenge_progress"


class Attempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    day = models.DateField()
    game = models.CharField(max_length=16)
    snapshot = models.JSONField()
    state = models.JSONField(default=dict)
    deadline = models.DateTimeField(null=True)
    result = models.JSONField(null=True)

    class Meta:
        db_table = "challenge_attempt"
        constraints = [
            models.UniqueConstraint(fields=["user", "day"], name="challenge_user_day_unique"),
        ]
        indexes = [models.Index(fields=["day", "game"], name="challenge_day_game_idx")]
        verbose_name = "شرکت در چالش"
        verbose_name_plural = "سوابق شرکت در چالش"
