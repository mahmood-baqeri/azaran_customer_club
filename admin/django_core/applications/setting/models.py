# Path: applications/setting/models.py

from django.db import models
from django.utils.text import slugify

from applications.core.fileManager import ImageProcessingMixin, ImageProcessingMixinInTranslate
from applications.core.keyValue import appSettings

from applications.core.baseModel import SoftDeleteModel, BaseModel

#######################################
##   Setting
#######################################
class Setting(ImageProcessingMixin, models.Model):
    key = models.CharField(max_length=100, choices=appSettings(), unique=True, verbose_name="Key")
    value_file = models.ImageField(verbose_name="photo")
    value_text = models.TextField(null=True, blank=True, verbose_name="text", max_length=500)

    def __str__(self):
        return self.get_key_display()

    class Meta:
        db_table = "setting"


#######################################
#  slider
#######################################
class Slider(ImageProcessingMixin, models.Model):
    class Audience(models.TextChoices):
        ALL = "all", "همه کاربران"
        SELLER = "seller", "فروشنده"
        EXECUTIVE = "executive", "مجری"

    class Destination(models.TextChoices):
        SURVEY = "survey", "نظرسنجی"
        PROJECT = "project", "ثبت پروژه"
        FACTOR = "factor", "ثبت فاکتور"
        INVITE = "invite", "معرفی همکاران"
        GIFTS = "gifts", "ویترین هدایا"
        CHALLENGE = "challenge", "چالش روز"

    destination = models.CharField(max_length=16, choices=Destination.choices, blank=True, verbose_name="مقصد")
    position = models.PositiveIntegerField(default=1, verbose_name="ترتیب نمایش")
    audience = models.CharField(
        max_length=16, choices=Audience.choices, default=Audience.ALL,
        verbose_name="ماهیت کاربر",
    )
    title = models.CharField(verbose_name="عنوان", max_length=255)
    paragraph = models.CharField(verbose_name="متن دوم", max_length=255)
    is_active = models.BooleanField(default=False, verbose_name="فعال/غیرفعال")
    photo = models.ImageField(verbose_name="photo")

    def __str__(self):
        return self.title

    class Meta:
        db_table = "setting_slider"
        ordering = ["position", "pk"]


#######################################
#  Province
#######################################
class Province(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="نام استان")
    code = models.CharField(max_length=10, unique=True, null=True, blank=True, verbose_name="کد استان")

    class Meta:
        db_table = 'setting_province'
        verbose_name = 'استان'
        verbose_name_plural = 'استان‌ها'
        ordering = ['name']

    def __str__(self):
        return self.name


#######################################
#  City
#######################################
class City(models.Model):
    province = models.ForeignKey(Province,  on_delete=models.CASCADE,  related_name='cities', verbose_name="استان")
    name = models.CharField(max_length=100, verbose_name="نام شهر")

    class Meta:
        db_table = 'setting_city'
        verbose_name = 'شهر'
        verbose_name_plural = 'شهرها'
        ordering = ['name']
        # ✅ جلوگیری از ثبت شهر تکراری در یک استان
        unique_together = ('province', 'name')

    def __str__(self):
        return f"{self.name} ({self.province.name})"


def setting__ad__store(request, item=None):
    pass
