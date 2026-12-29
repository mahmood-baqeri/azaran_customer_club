# Path: applications/user/repositories.py

# applications/user/repositories.py

import logging

from django.db import transaction
from django.utils import timezone

from applications.core.utils import handle_get_file

from .models import JobCertificate, User, UserProfile

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# USER — Store (create / update)
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def user__store(request, cleaned_user, cleaned_profile, item=None, *, panel_edit=False):
    """ذخیره/به‌روزرسانی کاربر + پروفایل در یک تراکنش.

    Args:
        request: HttpRequest (برای آواتار)
        cleaned_user: dict خروجی user__clean__data[0]
        cleaned_profile: dict خروجی user__clean__data[1]
        item: نمونه‌ی موجود برای update؛ None برای create

    Returns:
        (user, generated_password)
    """
    if not cleaned_user:
        raise ValueError("cleaned_user is required")

    user_fields = dict(cleaned_user)
    password = user_fields.pop("password", None)
    generated_password = user_fields.pop("generated_password", None)

    new_avatar = handle_get_file(request, "avatar")

    if item is None:
        item = User(**user_fields)
        if password:
            item.set_password(password)
        else:
            item.set_unusable_password()
        if new_avatar:
            item.avatar = new_avatar
        item.save()
    else:
        for k, v in user_fields.items():
            setattr(item, k, v)
        if password:
            item.set_password(password)
        if new_avatar:
            item.avatar = new_avatar
        item.save()

    # ── پروفایل ──
    profile, _created = UserProfile.objects.get_or_create(user=item)

    for k, v in cleaned_profile.items():
        if k == "birth_date" and v:
            import datetime
            try:
                v = datetime.datetime.strptime(v, "%Y-%m-%d").date()
            except ValueError:
                v = None
        setattr(profile, k, v)
    if panel_edit:
        profile._skip_birth_reward = True
    profile.save()

    return item, generated_password


# ═══════════════════════════════════════════════════════════
# USER — Delete
# ═══════════════════════════════════════════════════════════
def user__delete(user):
    """حذف کاربر — روی SoftDeleteModel، soft delete انجام می‌شود."""
    user.delete()


# ═══════════════════════════════════════════════════════════
# USER — Verify mobile (action)
# ═══════════════════════════════════════════════════════════
def user__verify_mobile(user):
    """تایید دستی موبایل — idempotent"""
    if user.is_mobile_verified:
        return False
    user.is_mobile_verified = True
    user.save(update_fields=["is_mobile_verified", "updated_at"])
    return True


# ═══════════════════════════════════════════════════════════
# USER — Toggle active
# ═══════════════════════════════════════════════════════════
def user__toggle_active(user):
    """فعال/غیرفعال — idempotent"""
    user.is_active = not user.is_active
    user.save(update_fields=["is_active", "updated_at"])
    return user.is_active


# ═══════════════════════════════════════════════════════════
# CERTIFICATE — Approve / Reject
# ═══════════════════════════════════════════════════════════
def certificate__approve(cert: JobCertificate):
    return _review_certificate(cert, approved=True, reason="")


def certificate__reject(cert: JobCertificate, reason: str):
    reason = reason.strip()
    if not reason or len(reason) > 500:
        raise ValueError("علت رد باید بین ۱ تا ۵۰۰ نویسه باشد")
    return _review_certificate(cert, approved=False, reason=reason)


@transaction.atomic
def _review_certificate(cert, *, approved, reason):
    current = JobCertificate.objects.select_for_update().filter(pk=cert.pk).first()
    if current is None or (current.is_verified == approved and current.rejection_reason == reason):
        return False
    current.is_verified = approved
    current.rejection_reason = reason
    current.verified_at = timezone.now() if approved else None
    current.save(update_fields=["is_verified", "rejection_reason", "verified_at", "updated_at"])
    return True





# ═══════════════════════════════════════════════════════════
# MANAGER — Store (create / update)
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def manager__store(request, cleaned_user, cleaned_profile, item=None):
    """ایجاد/ویرایش مدیر — از user__store استفاده می‌کند ولی is_staff/nature را قطعی می‌کند."""
    # اطمینان از مقادیر الزامی مدیر
    cleaned_user["is_staff"] = True
    cleaned_user["nature"] = "manager"

    user, generated_password = user__store(
        request, cleaned_user, cleaned_profile, item=item
    )

    # در صورت وجود، is_superuser از قبل در cleaned_user هست و در user__store اعمال شده
    return user, generated_password


# ═══════════════════════════════════════════════════════════
# MANAGER — Delete
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def manager__delete(manager_id, current_user):
    """حذف مدیر — جلوگیری از حذف خود."""
    if current_user.id == manager_id:
        raise ValueError("نمی‌توانید حساب خودتان را حذف کنید")

    item = User.objects.select_for_update().filter(id=manager_id).first()
    if not item:
        raise ValueError("مدیر یافت نشد")

    # جلوگیری از حذف آخرین سوپریوزر
    if item.is_superuser:
        other_superusers = User.objects.filter(
            is_superuser=True, is_active=True
        ).exclude(pk=item.pk).count()
        if other_superusers == 0:
            raise ValueError("نمی‌توانید آخرین سوپریوزر را حذف کنید")

    item.delete()


# ═══════════════════════════════════════════════════════════
# MANAGER — Toggle active
# ═══════════════════════════════════════════════════════════
def manager__toggle_active(manager_id, current_user):
    """فعال/غیرفعال — جلوگیری از toggle خود + آخرین سوپریوزر."""
    if current_user.id == manager_id:
        raise ValueError("نمی‌توانید وضعیت حساب خودتان را تغییر دهید")

    item = User.objects.filter(id=manager_id).first()
    if not item:
        raise ValueError("مدیر یافت نشد")

    # اگر در حال غیرفعال کردن آخرین سوپریوزر فعال هستیم → جلوگیری
    if item.is_superuser and item.is_active:
        other_superusers = User.objects.filter(
            is_superuser=True, is_active=True
        ).exclude(pk=item.pk).count()
        if other_superusers == 0:
            raise ValueError("نمی‌توانید آخرین سوپریوزر فعال را غیرفعال کنید")

    item.is_active = not item.is_active
    item.save(update_fields=["is_active", "updated_at"])
    return item.is_active