# Path: applications/promotion/repositories.py

# applications/promotion/repositories.py

import logging

from django.db import transaction

from applications.core.utils import handle_get_file

from .models import (
    Promotion,
    PromotionItem,
    PromotionOrder,
    PromotionalOrderLog,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# PROMOTION
# ═══════════════════════════════════════════════════════════
def _save_versioned(item, **kwargs):
    """Advance the optimistic lock even on a low-resolution clock."""
    from datetime import timedelta
    previous = item.updated_at
    item.save(**kwargs)
    if previous is not None and item.updated_at <= previous:
        new_version = previous + timedelta(microseconds=1)
        type(item).objects.filter(pk=item.pk, updated_at=item.updated_at).update(updated_at=new_version)
        item.updated_at = new_version


def promotion__store(cleaned, item=None):
    """ذخیره/به‌روزرسانی پک تبلیغاتی"""
    if not cleaned:
        raise ValueError("cleaned data is required")

    if item is None:
        item = Promotion.objects.create(**cleaned)
    else:
        for k, v in cleaned.items():
            setattr(item, k, v)
        _save_versioned(item)
    return item


# ═══════════════════════════════════════════════════════════
# PROMOTION ITEM
# ═══════════════════════════════════════════════════════════
def promotion_item__store(request, promotion, cleaned, item=None):
    """ذخیره/به‌روزرسانی آیتم پک"""
    if not cleaned:
        raise ValueError("cleaned data is required")

    new_photo = handle_get_file(request, "photo")

    if item is None:
        item = PromotionItem.objects.create(
            promotion=promotion,
            photo=new_photo or None,
            **cleaned,
        )
    else:
        for k, v in cleaned.items():
            setattr(item, k, v)
        if new_photo:
            item.photo = new_photo
        _save_versioned(item)

    return item


def promotion_item__delete(item):
    """حذف آیتم — هیچ سفارشی به آن وابسته نیست"""
    item.delete()


# ═══════════════════════════════════════════════════════════
# ORDER — Workflow
# ═══════════════════════════════════════════════════════════
VALID_TRANSITIONS = {
    PromotionOrder.Status.PENDING: {
        PromotionOrder.Status.APPROVED,
        PromotionOrder.Status.REJECTED,
        PromotionOrder.Status.CANCELLED,
    },
    PromotionOrder.Status.APPROVED: {
        PromotionOrder.Status.SHIPPED,
        PromotionOrder.Status.REJECTED,
        PromotionOrder.Status.CANCELLED,
    },
    PromotionOrder.Status.SHIPPED: {
        PromotionOrder.Status.DELIVERED,
        PromotionOrder.Status.RETURNED,
    },
    PromotionOrder.Status.DELIVERED: {PromotionOrder.Status.RETURNED},
    PromotionOrder.Status.REJECTED: set(),
    PromotionOrder.Status.CANCELLED: set(),
    PromotionOrder.Status.RETURNED: set(),
}


def order__available_transitions(order):
    return [
        {"value": s, "label": dict(PromotionOrder.Status.choices)[s]}
        for s in PromotionOrder.Status.values if s in VALID_TRANSITIONS.get(order.status, set())
    ]


def _is_valid_transition(current, new):
    return new in VALID_TRANSITIONS.get(current, set())


@transaction.atomic
def order__change_status(order, cleaned, changed_by):
    order = PromotionOrder.objects.select_for_update().get(pk=order.pk)
    if cleaned.get("version") != order.updated_at.isoformat():
        raise ValueError("اطلاعات سفارش تغییر کرده است. دوباره بررسی کنید.")
    new_status = cleaned["new_status"]
    tracking_code = cleaned["tracking_code"]
    note = cleaned["note"]

    if not _is_valid_transition(order.status, new_status):
        raise ValueError("تغییر وضعیت نامعتبر است")

    if new_status == PromotionOrder.Status.SHIPPED and not tracking_code:
        raise ValueError("برای ارسال، کد رهگیری الزامی است")

    old_status = order.status
    order.status = new_status
    update_fields = ["status", "updated_at"]
    if new_status == PromotionOrder.Status.SHIPPED:
        order.tracking_code = tracking_code
        update_fields.append("tracking_code")

    _save_versioned(order, update_fields=update_fields)
    PromotionalOrderLog.objects.create(
        order=order,
        from_status=old_status,
        to_status=new_status,
        changed_by=changed_by,
        action="status_change",
        note=note or None,
    )
    return order


@transaction.atomic
def order__assign(order, assigned_to, changed_by):
    order = PromotionOrder.objects.select_for_update().get(pk=order.pk)
    order.assigned_to = assigned_to
    _save_versioned(order, update_fields=["assigned_to", "updated_at"])
    PromotionalOrderLog.objects.create(
        order=order,
        from_status=order.status,
        to_status=order.status,
        changed_by=changed_by,
        action="assign",
        note=f"واگذاری به {assigned_to.get_full_name() if assigned_to else 'هیچ‌کس'}",
    )
    return order