from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.core.validators import validate_email
from django.db import transaction
from django.shortcuts import get_object_or_404

from applications.core.keyValue import appSettings, settingPhoto
from applications.core.review_panel import validate_upload
from applications.user.member_panel import digits
from .models import Setting, Slider


AUDIENCES = {"all": "همه اعضا", "executive": "مجریان", "seller": "فروشندگان"}
KEYS = dict(appSettings())


def page_for(request, rows):
    count = request.GET.get("count", "")
    size = int(count) if count.isdecimal() and len(count) <= 3 else 20
    return Paginator(rows, max(1, min(100, size))).get_page(request.GET.get("page"))


def check_photo(upload, current):
    if upload is not None:
        validate_upload(upload, limit=5)
    elif not current:
        raise ValueError("تصویر را انتخاب کنید.")


def renumber(rows):
    changed = []
    for position, row in enumerate(rows, 1):
        if row.position != position:
            row.position = position
            changed.append(row)
    if changed:
        Slider.objects.bulk_update(changed, ["position"])


@transaction.atomic
def store_slide(request, pk=None, *, remove=False):
    rows = list(Slider.objects.select_for_update().order_by("position", "pk"))
    slide = Slider()
    if pk is not None:
        slide = next((row for row in rows if row.pk == pk), None)
        if not slide:
            raise ValueError("بنر دیگر در فهرست نیست.")
        rows.remove(slide)
    if remove:
        slide.delete()
        renumber(rows)
        return
    data = request.POST
    title = data.get("title", "").strip()
    audience = data.get("audience")
    destination = data.get("destination")
    position = data.get("position", "").strip()
    if not title or len(title) > 255:
        raise ValueError("عنوان بنر را حداکثر در ۲۵۵ نویسه بنویسید.")
    if audience not in AUDIENCES or destination not in Slider.Destination.values:
        raise ValueError("مخاطب و مقصد معتبر انتخاب کنید.")
    if destination == "project" and audience != "executive":
        raise ValueError("بنر ثبت پروژه فقط برای مجریان است.")
    if destination == "factor" and audience != "seller":
        raise ValueError("بنر ثبت فاکتور فقط برای فروشندگان است.")
    if not position.isdecimal() or len(position) > 9 or not 1 <= int(position) <= len(rows) + 1:
        raise ValueError(f"ترتیب نمایش باید بین ۱ و {len(rows) + 1} باشد.")
    if data.get("is_active") not in ("1", "0"):
        raise ValueError("وضعیت بنر را انتخاب کنید.")
    upload = request.FILES.get("photo")
    check_photo(upload, slide.photo)
    if upload:
        slide.photo = upload
    slide.title = title
    slide.audience = audience
    slide.destination = destination
    slide.is_active = data["is_active"] == "1"
    slide.position = int(position)
    slide.save()
    rows.insert(slide.position - 1, slide)
    renumber(rows)


@transaction.atomic
def store_setting(request, pk=None):
    row = get_object_or_404(Setting.objects.select_for_update(), pk=pk) if pk else Setting()
    key = row.key if pk else request.POST.get("key")
    if key not in KEYS:
        raise ValueError("گزینهٔ معتبر انتخاب کنید.")
    if not pk and Setting.objects.filter(key=key).exists():
        raise ValueError("این تنظیم قبلاً ثبت شده است.")
    row.key = key
    if key in settingPhoto():
        upload = request.FILES.get("theValue")
        check_photo(upload, row.value_file)
        if upload:
            row.value_file = upload
    else:
        text = request.POST.get("theValue", "").strip()
        if not text or len(text) > 500:
            raise ValueError("مقدار را حداکثر در ۵۰۰ نویسه بنویسید.")
        if key == "Email":
            try:
                validate_email(text)
            except ValidationError:
                raise ValueError("نشانی ایمیل معتبر نیست.") from None
        if key == "Phone":
            text = digits(text)
            if not text.lstrip("+").isdecimal() or text.count("+") > 1:
                raise ValueError("شماره تلفن را با ارقام و در صورت نیاز با پیش‌شمارهٔ + وارد کنید.")
        row.value_text = text
    row.save()
