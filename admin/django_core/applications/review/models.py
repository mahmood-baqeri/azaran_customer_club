from django.db import models
from applications.core.baseModel import BaseModel
from applications.user.models import User


class ReviewTopic(BaseModel):
    title = models.CharField(max_length=150, verbose_name="عنوان موضوع")
    image = models.ImageField(upload_to="review/topics/", blank=True, verbose_name="تصویر موضوع")
    feedback_fields = models.JSONField(default=list, blank=True, verbose_name="عنوان دیدگاه‌های اختیاری")
    position = models.PositiveIntegerField(default=0, verbose_name="ترتیب")
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        db_table = "review_topic"
        ordering = ["position", "pk"]
        verbose_name = "موضوع نظرسنجی"
        verbose_name_plural = "موضوعات نظرسنجی"

    def __str__(self):
        return self.title


class ReviewQuestion(BaseModel):
    class Kind(models.TextChoices):
        RATING = "rating", "امتیاز رضایت"
        CHOICE = "choice", "چندگزینه‌ای"
        TEXT = "text", "متن"

    topic = models.ForeignKey(ReviewTopic, null=True, blank=True, on_delete=models.PROTECT,
                              related_name="questions", verbose_name="موضوع")
    question = models.CharField(max_length=255, verbose_name="متن سؤال")
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.RATING, verbose_name="نوع پاسخ")
    options = models.JSONField(default=list, blank=True, verbose_name="گزینه‌ها")
    position = models.PositiveIntegerField(default=0, verbose_name="ترتیب")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    depends_on = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="dependent_questions", verbose_name="سؤال شرطی")
    condition_value = models.CharField(max_length=100, blank=True, verbose_name="گزینه فعال‌کننده")

    class Meta:
        db_table = "review_question"
        ordering = ["position", "pk"]
        verbose_name = "سؤال نظرسنجی"
        verbose_name_plural = "سؤالات نظرسنجی"

    def __str__(self):
        return self.question


class SurveySchedule(models.Model):
    delay_days = models.PositiveSmallIntegerField(null=True, blank=True)


class ReviewSubmission(BaseModel):
    delay_days = models.PositiveSmallIntegerField(null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="review_submissions")
    topic = models.ForeignKey(ReviewTopic, on_delete=models.PROTECT, related_name="submissions")
    week_start = models.DateField(verbose_name="شنبه هفته")
    topic_title = models.CharField(max_length=150)
    points = models.PositiveIntegerField(default=0)
    feedback = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "review_submission"
        constraints = [
            models.UniqueConstraint(fields=["user", "topic"], name="review_user_topic_unique"),
            models.UniqueConstraint(fields=["user", "week_start"], condition=models.Q(delay_days__isnull=True), name="review_user_week_unique"),
        ]
        ordering = ["-created_at"]


class ReviewAnswer(BaseModel):
    class AnswerItem(models.TextChoices):
        VeryLittle = "very_little", "خیلی ناراضی"
        Little = "little", "ناراضی"
        Average = "average", "متوسط"
        ALot = "a_lot", "راضی"
        VeryMuch = "very_much", "خیلی راضی"
        Unknown = "unknown", "اطلاعی ندارم"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="review_answers")
    question = models.ForeignKey(ReviewQuestion, on_delete=models.PROTECT, related_name="answers")
    submission = models.ForeignKey(ReviewSubmission, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="answers")
    answer = models.CharField(max_length=500, verbose_name="پاسخ")
    explanation = models.TextField(blank=True, verbose_name="توضیحات")
    question_text = models.CharField(max_length=255, blank=True)
    answer_label = models.CharField(max_length=500, blank=True)
    admin_note = models.TextField(blank=True, verbose_name="یادداشت مدیر")

    class Meta:
        db_table = "review_answer"
        verbose_name = "پاسخ نظرسنجی"
        verbose_name_plural = "پاسخ‌های نظرسنجی"
        constraints = [models.UniqueConstraint(fields=["user", "question"], name="unique_user_question_answer")]

    def get_answer_display(self):
        return self.answer_label or dict(self.AnswerItem.choices).get(self.answer, self.answer)

    def __str__(self):
        return f"پاسخ {self.user_id} به سؤال {self.question_id}"
