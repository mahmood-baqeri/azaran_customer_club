# Path: applications/gift/repositories.py

# applications/gift/repositories.py

import logging

from django.db import transaction
from django.db.models import F

from django.utils import timezone
from applications.score.models import UserScore, UserScoreLog
from applications.user.member_panel import digits, parse_date, jalali
from .models import Gift, GiftOrder, GiftOrderLog

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# GIFT — Store (create / update)
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def gift__store(request, cleaned, item=None):
    if not cleaned:
        raise ValueError("cleaned data is required")

    fields = {
        "title":       cleaned["title"],
        "for_user":    cleaned["for_user"],
        "description": cleaned["description"] or "",
        "azar_value":  cleaned["azar_value"],
        "stock":       cleaned["stock"],
        "is_active":   cleaned["is_active"],
    }

    if item is None:
        item = Gift(**fields)
    else:
        item = Gift.objects.select_for_update().get(pk=item.pk)
        if (request.POST.get("version") != item.updated_at.isoformat()
                or request.POST.get("original_stock") != str(item.stock)):
            raise ValueError("اطلاعات یا موجودی تغییر کرده است. هدیه را دوباره باز کنید.")
        removed = set(request.POST.getlist("remove"))
        if removed:
            item.gallery = [p for p in (item.gallery or []) if p not in removed]
        for k, v in fields.items():
            setattr(item, k, v)

    # photo → میکسین خودش WebP می‌کند (چون _committed فیکس شد)
    new_photo = request.FILES.get("photo")
    if new_photo:
        item.photo = new_photo

    item.save()

    # gallery → process_gallery از میکسین (WebP + لیست JSON)
    new_gallery = request.FILES.getlist("gallery") or []
    if new_gallery:
        item.process_gallery("gallery", new_gallery, replace=False)

    return item


# ═══════════════════════════════════════════════════════════
# ORDER — Workflow constants
# ═══════════════════════════════════════════════════════════
S = GiftOrder.Status
VALID_TRANSITIONS = {
    S.PENDING: (S.APPROVED, S.REJECTED, S.CANCELLED),
    S.APPROVED: (S.PREPARING, S.SHIPPED, S.REJECTED, S.CANCELLED),
    S.PREPARING: (S.SHIPPED, S.CANCELLED),
    S.SHIPPED: (S.SHIPPED, S.DELIVERED, S.RETURNED),
    S.DELIVERED: (S.RETURNED,),
}


def order__available_transitions(order):
    return [{"value": s, "label": s.label} for s in VALID_TRANSITIONS.get(order.status, ())]


def _release(order, actor, target):
    # FastAPI reserves both stock and points at creation, not approval.
    amount = order.total_azar_value
    logs = UserScoreLog.objects.filter(user_id=order.user_id, reference_type="gift_order",
                                       reference_id=str(order.pk))
    debit = logs.select_for_update().filter(transaction_code="GIFT_REDEEM", direction="spent").first()
    if order.logs.filter(action="refund").exists() or logs.filter(transaction_code="ORDER_REFUND").exists():
        raise ValueError("این سفارش قبلاً استرداد شده است.")
    if (debit and (debit.is_reversed or debit.amount != amount)) or (
            not debit and (amount or not order.logs.filter(action="create").exists())):
        raise ValueError("تراکنش مصرف امتیاز سفارش قابل تأیید نیست. سوابق امتیاز را بررسی کنید.")
    Gift.objects.filter(pk=order.gift_id).update(stock=F("stock") + order.quantity)
    if amount:
        score = UserScore.objects.select_for_update().get(user_id=order.user_id)
        before = score.current_balance
        score.current_balance += amount
        score.total_spent -= amount
        score.save(update_fields=["current_balance", "total_spent", "updated_at"])
        UserScoreLog.objects.create(
            user_id=order.user_id, transaction_code="ORDER_REFUND", direction="earned",
            amount=amount, balance_before=before, balance_after=score.current_balance,
            source="admin" if actor.is_staff else "system", created_by=actor,
            reference_type="gift_order", reference_id=str(order.pk), reverses_log=debit,
            reason=f"برگشت امتیاز سفارش هدیه {order.pk}")
        debit.is_reversed = True
        debit.reversed_at = timezone.now()
        debit.save(update_fields=["is_reversed", "reversed_at"])
    GiftOrderLog.objects.create(order=order, changed_by=actor, action="refund",
        from_status=order.status, to_status=target, note=f"بازگشت {amount} امتیاز و {order.quantity} عدد به موجودی")


@transaction.atomic
def order__change_status(order, cleaned, changed_by):
    current = GiftOrder.objects.select_for_update().get(pk=order.pk)
    if (current.status != order.status or current.user_id != order.user_id
            or cleaned.get("version") != current.updated_at.isoformat()):
        raise ValueError("سفارش تغییر کرده است. آن را دوباره باز کنید.")
    order = current
    target = cleaned["new_status"]
    if target not in VALID_TRANSITIONS.get(order.status, ()):
        raise ValueError("تغییر وضعیت نامعتبر است.")
    note = cleaned.get("note", "").strip()
    if target == S.REJECTED:
        if not note:
            raise ValueError("برای رد سفارش، علت را وارد کنید.")
        order.rejection_reason = note
    if target in (S.SHIPPED, S.DELIVERED):
        carrier = cleaned.get("carrier")
        if carrier not in GiftOrder.Carrier.values:
            raise ValueError("روش ارسال را انتخاب کنید.")
        try:
            sent = parse_date(cleaned.get("sent_at", ""))
        except (ValueError, OverflowError):
            raise ValueError("تاریخ ارسال معتبر نیست.") from None
        if not timezone.localdate(order.created_at) <= sent <= timezone.localdate():
            raise ValueError("تاریخ ارسال باید بین زمان ثبت سفارش و امروز باشد.")
        code = digits(cleaned.get("tracking_code", "").strip())
        if not code and carrier != GiftOrder.Carrier.PICKUP:
            raise ValueError("کد رهگیری یا شماره رسید را وارد کنید.")
        order.sent_at, order.carrier, order.tracking_code = sent, carrier, code
        note = f"{order.get_carrier_display()} · {jalali(sent)} · {code or 'بدون کد'}"
    if target in (S.REJECTED, S.CANCELLED, S.RETURNED):
        _release(order, changed_by, target)
    previous = order.status
    order.status = target
    order.save(update_fields=["status", "sent_at", "carrier", "tracking_code", "rejection_reason", "updated_at"])
    GiftOrderLog.objects.create(order=order, from_status=previous, to_status=target,
        changed_by=changed_by, action="status_change", note=note or None)
    return order


@transaction.atomic
def order__assign(order, assigned_to, changed_by):
    order = GiftOrder.objects.select_for_update().get(pk=order.pk)
    order.assigned_to = assigned_to
    order.save(update_fields=["assigned_to", "updated_at"])
    GiftOrderLog.objects.create(
        order=order,
        from_status=order.status,
        to_status=order.status,
        changed_by=changed_by,
        action="assign",
        note=f"واگذاری به {assigned_to.get_full_name() if assigned_to else 'هیچ‌کس'}",
    )
    return order


# ═══════════════════════════════════════════════════════════
# ORDER — Save note
# ═══════════════════════════════════════════════════════════
def order__save_note(order, note):
    order.internal_note = note
    order.save(update_fields=["internal_note", "updated_at"])
    return order


