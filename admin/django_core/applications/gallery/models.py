# Path: applications/gallery/models.py

# applications/gallery/models.py

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

from applications.core.baseModel import BaseModel
from applications.user.models import User


#######################################
# Gallery (پست‌های گالری)
#######################################
class Gallery(BaseModel):
    class Status(models.TextChoices):
        PENDING  = "pending",  "در انتظار"
        APPROVED = "approved", "تایید شده"
        REJECTED = "rejected", "رد شده"

    # ── هویت ────────────────────────────────────────
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_gallery_posts", verbose_name="کاربر (ثبت‌کننده)")
    user_nature = models.CharField(
        max_length=16, choices=User.UserNature.choices,
        default=User.UserNature.USER, verbose_name="ماهیت کاربر",
    )
    status = models.CharField(max_length=20,  choices=Status.choices, default=Status.PENDING, verbose_name="وضعیت")

    # ── تصویر ────────────────────────────────────────
    photo = models.ImageField(upload_to="gallery/%Y/%m/", validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])])

    # ── اطلاعات ─────────────────────────────────────
    caption = models.CharField(max_length=255, null=True, blank=True, verbose_name="کپشن")
    location = models.CharField(max_length=255, null=True, blank=True, verbose_name="لوکیشن")

    province = models.ForeignKey(
        "app_setting.Province", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="gallery_posts", verbose_name="استان",
    )

    city = models.ForeignKey(
        "app_setting.City", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="gallery_posts", verbose_name="شهر",
    )

    def save(self, *args, **kwargs):
        if self._state.adding and self.user_id:
            self.user_nature = self.user.nature
        super().save(*args, **kwargs)

    @property
    def location_display(self):
        return "، ".join(x.name for x in (self.province, self.city) if x) or self.location

    class Meta:
        db_table = "gallery_gallery"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user_nature", "status", "-created_at"], name="gallery_nature_status_idx"),
            models.Index(fields=["status"]),
            models.Index(fields=["user", "-created_at"]),
        ]
        verbose_name = "پست گالری"
        verbose_name_plural = "پست‌های گالری"

    def __str__(self):
        return f"گالری #{self.id} - {self.user.mobile} [{self.get_status_display()}]"


#######################################
# Gallery Like (لایک‌های گالری)
#######################################
class GalleryLike(BaseModel):
    
    # ── هویت ────────────────────────────────────────
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="gallery_likes", verbose_name="کاربر (لایک‌کننده)")
    gallery = models.ForeignKey(Gallery, on_delete=models.CASCADE,  related_name="likes", verbose_name="پست گالری")

    class Meta:
        db_table = "gallery_like"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["gallery"]), # 👈 اضافه شد: برای جستجوی سریع لایک‌های یک پست
        ]
        # 👈 اضافه شد: جلوگیری از لایک تکراری توسط یک کاربر برای یک پست
        constraints = [
            models.UniqueConstraint(
                fields=["user", "gallery"], 
                name="unique_user_gallery_like"
            )
        ]
        verbose_name = "لایک گالری"
        verbose_name_plural = "لایک‌های گالری"

    def __str__(self):
        return f"{self.user.mobile} liked Gallery #{self.gallery_id}"


class GalleryReview(models.Model):
    gallery = models.ForeignKey(Gallery, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=20, choices=Gallery.Status.choices)
    reason = models.TextField(blank=True, max_length=2000)
    points = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        indexes = [models.Index(fields=["gallery", "-id"], name="gallery_review_latest")]
        verbose_name = "بررسی عکس گالری"
