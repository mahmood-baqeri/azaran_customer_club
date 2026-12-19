# Path: applications/learn/models.py

# applications/learn/models.py

from django.db import models
from django.core.validators import FileExtensionValidator
from applications.core.fileManager import ImageProcessingMixin
from applications.core.baseModel import BaseModel

#######################################
# Learn (آموزش‌ها)
#######################################
class LearnCategory(models.Model):
    title = models.CharField(max_length=100, unique=True, verbose_name="عنوان")
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        ordering = ["title"]
        verbose_name = "دستهٔ آموزش"
        verbose_name_plural = "دسته‌های آموزش"

    def __str__(self):
        return self.title


class Learn(ImageProcessingMixin, BaseModel):   
    class Size(models.TextChoices):
        HALF = "half", "نیم صفحه"
        FULL = "full", "تمام صفحه"

    category = models.ForeignKey(
        LearnCategory, on_delete=models.PROTECT, related_name="videos",
        null=True, blank=True, verbose_name="دسته",
    )
    video = models.FileField(
        upload_to="learn/videos/%Y/%m/", blank=True,
        validators=[FileExtensionValidator(["mp4", "webm"])],
        verbose_name="فایل ویدیو",
    )

    title = models.CharField(max_length=255, verbose_name="عنوان")
    sub_text = models.CharField(max_length=255, verbose_name="توضیح", null=True, blank=True) # 👈 blank=True اضافه شد
    caption = models.CharField(max_length=255, verbose_name="کپشن", null=True, blank=True)   # 👈 blank=True اضافه شد
    full_text = models.TextField(verbose_name="متن کامل")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    size = models.CharField(max_length=20, choices=Size.choices, default=Size.HALF, verbose_name="عرض صفحه")
    time = models.IntegerField(null=True, blank=True, verbose_name="تایم مطالعه (دقیقه)")

    # ── تصویر ────────────────────────────────
    photo = models.ImageField(
        upload_to="learn/%Y/%m/", 
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
        verbose_name="تصویر"
    )

    class Meta:
        db_table = 'learn_learn'
        verbose_name = "آموزش"
        verbose_name_plural = "آموزش‌ها"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title 