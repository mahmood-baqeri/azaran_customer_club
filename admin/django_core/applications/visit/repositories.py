# Path: applications/visit/repositories.py

# applications/visit/repositories.py

import logging

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import RequestVisit, Visit

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# VISIT — Store
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def visit__store(cleaned, item=None):
    if item is None:
        item = Visit()
    else:
        item = Visit.objects.select_for_update().get(pk=item.pk)
    capacity = cleaned.get("capacity")
    if item.pk and capacity is not None and capacity < occupied(item):
        raise ValueError("ظرفیت از تعداد افراد تأییدشده و در انتظار کمتر است.")
    item.title = cleaned.get("title",item.title)
    item.date = cleaned.get("date")
    item.capacity = capacity
    item.is_active = cleaned["is_active"]
    item.save()
    return item


# ═══════════════════════════════════════════════════════════
# VISIT — Delete
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def visit__delete(visit_id):
    item = Visit.objects.select_for_update().filter(id=visit_id).first()
    if not item:
        raise ValueError("بازدید یافت نشد")

    # جلوگیری از حذف بازدیدی که درخواست تأیید‌شده دارد
    approved = item.requests.filter(status=RequestVisit.Status.APPROVED).count()
    if approved > 0:
        raise ValueError(
            f"این بازدید {approved} درخواست تأیید‌شده دارد و قابل حذف نیست"
        )

    item.delete()


# ═══════════════════════════════════════════════════════════
# VISIT — Toggle active
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def visit__toggle_active(visit_id):
    item = Visit.objects.select_for_update().filter(id=visit_id).first()
    if not item:
        raise ValueError("بازدید یافت نشد")
    item.is_active = not item.is_active
    item.save(update_fields=["is_active", "updated_at"])
    return item.is_active


# ═══════════════════════════════════════════════════════════
# VISIT — Stats helper
# ═══════════════════════════════════════════════════════════
def seats(prefix=""):
    from django.db.models import Count
    active = Q(**{prefix+"status__in":["pending","approved"]})
    companion = Q(**{prefix+"have_companion":True})
    return Count(prefix+"pk",filter=active) + Count(prefix+"pk",filter=active & companion)


def occupied(visit):
    return visit.requests.aggregate(people=seats())["people"]


def check_registration(visit, companion):
    if not visit.is_active or not visit.date or visit.date <= timezone.now():
        raise ValueError("این بازدید برای ثبت درخواست در دسترس نیست.")
    if visit.capacity is not None and occupied(visit) + 1 + int(companion) > visit.capacity:
        raise ValueError("ظرفیت باقی‌مانده برای این تعداد نفر کافی نیست.")


def visit__stats(visit):
    from django.db.models import Count
    stats = visit.requests.aggregate(
        approved=Count("pk",filter=Q(status="approved")),
        pending=Count("pk",filter=Q(status="pending")),
        rejected=Count("pk",filter=Q(status="rejected")),
        total=Count("pk"), people=seats(),
    )
    stats["remaining"] = None if visit.capacity is None else max(0,visit.capacity-stats["people"])
    return stats


@transaction.atomic
def request__approve(request_id):
    req = (
        RequestVisit.objects
        .select_for_update()
        .filter(id=request_id)
        .first()
    )
    if not req:
        raise ValueError("درخواست یافت نشد")

    if req.status == RequestVisit.Status.APPROVED:
        raise ValueError("این درخواست قبلاً تأیید شده است")
    if req.status == RequestVisit.Status.REJECTED:
        raise ValueError("درخواست رد شده و قابل تأیید نیست")

    # قفل روی Visit برای جلوگیری از race condition
    visit = Visit.objects.select_for_update().filter(id=req.visit_id).first()
    if not visit:
        raise ValueError("بازدید مربوطه یافت نشد")

    if not visit.is_active:
        raise ValueError("این بازدید غیرفعال شده است")

    if visit.capacity is not None:
        approved = visit.requests.filter(status="approved").aggregate(people=seats())["people"]
        if approved + 1 + int(req.have_companion) > visit.capacity:
            raise ValueError("ظرفیت بازدید برای این درخواست کافی نیست.")

    req.status = RequestVisit.Status.APPROVED
    req.approved_at = timezone.now()
    req.rejected_at = None
    req.rejection_reason = None
    req.save(update_fields=[
        "status", "approved_at", "rejected_at", "rejection_reason", "updated_at",
    ])
    return req


# ═══════════════════════════════════════════════════════════
# REQUEST — Reject
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def request__reject(request_id, reason):
    req = (
        RequestVisit.objects
        .select_for_update()
        .filter(id=request_id)
        .first()
    )
    if not req:
        raise ValueError("درخواست یافت نشد")

    if req.status == RequestVisit.Status.APPROVED:
        raise ValueError("درخواست تأیید‌شده قابل رد نیست")
    if req.status == RequestVisit.Status.REJECTED:
        raise ValueError("این درخواست قبلاً رد شده است")

    req.status = RequestVisit.Status.REJECTED
    req.rejected_at = timezone.now()
    req.rejection_reason = reason
    req.save(update_fields=["status", "rejected_at", "rejection_reason", "updated_at"])
    return req


# ═══════════════════════════════════════════════════════════
# REQUEST — Store (create by admin)
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def request__store(cleaned, item=None):
    if item is None:
        visit = Visit.objects.select_for_update().get(pk=cleaned["visit"].pk)
        check_registration(visit,cleaned["have_companion"])
        if visit.requests.filter(user=cleaned["user"]).exists():
            raise ValueError("درخواست این عضو قبلاً ثبت شده است.")
        item = RequestVisit(
            user=cleaned["user"],
            visit=cleaned["visit"],
            have_companion=cleaned["have_companion"],
            companion_name=cleaned.get("companion_name"),
            companion_family=cleaned.get("companion_family"),
            companion_mobile=cleaned.get("companion_mobile"),
            status=RequestVisit.Status.PENDING,
        )
    else:
        if item.status != RequestVisit.Status.PENDING:
            raise ValueError("فقط درخواست‌های در انتظار قابل ویرایش هستند")
        item.user = cleaned["user"]
        item.visit = cleaned["visit"]
        item.have_companion = cleaned["have_companion"]
        item.companion_name = cleaned.get("companion_name")
        item.companion_family = cleaned.get("companion_family")
        item.companion_mobile = cleaned.get("companion_mobile")

    item.save()
    return item


# ═══════════════════════════════════════════════════════════
# REQUEST — Delete
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def request__delete(request_id):
    req = RequestVisit.objects.select_for_update().filter(id=request_id).first()
    if not req:
        raise ValueError("درخواست یافت نشد")
    if req.status == RequestVisit.Status.APPROVED:
        raise ValueError("درخواست تأیید‌شده قابل حذف نیست")
    req.delete()