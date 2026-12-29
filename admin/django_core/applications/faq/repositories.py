# Path: applications/faq/repositories.py

# applications/faq/repositories.py

import logging

from django.db import transaction

from .models import Answer, Category, FAQ

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# CATEGORY — Store
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def category__store(cleaned, item=None):
    if item is None:
        item = Category(
            title=cleaned["title"],
            is_active=cleaned["is_active"],
        )
    else:
        item.title = cleaned["title"]
        item.is_active = cleaned["is_active"]

    item.save()
    return item


# ═══════════════════════════════════════════════════════════
# CATEGORY — Delete
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def category__delete(category_id):
    item = Category.objects.select_for_update().filter(id=category_id).first()
    if not item:
        raise ValueError("دسته‌بندی یافت نشد")

    faqs_count = item.faqs.count()
    if faqs_count > 0:
        raise ValueError(
            f"این دسته‌بندی {faqs_count} پرسش دارد و قابل حذف نیست"
        )

    item.delete()


# ═══════════════════════════════════════════════════════════
# CATEGORY — Toggle active
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def category__toggle_active(category_id):
    item = Category.objects.select_for_update().filter(id=category_id).first()
    if not item:
        raise ValueError("دسته‌بندی یافت نشد")
    item.is_active = not item.is_active
    item.save(update_fields=["is_active", "updated_at"])
    return item.is_active


@transaction.atomic
def answer__store(cleaned, faq_id, user):
    faq = FAQ.objects.select_for_update().get(pk=faq_id)
    if not faq.is_active:
        raise ValueError("قبل از ثبت پاسخ، سؤال باید منتشر شود.")
    return Answer.objects.create(faq=faq, user=user, **cleaned)


@transaction.atomic
def remove(model, pk):
    item = model.objects.select_for_update().get(pk=pk)
    item.delete()
