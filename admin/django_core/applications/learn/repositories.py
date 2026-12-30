# Path: applications/learn/repositories.py

# applications/review/repositories.py

import logging

from django.db import transaction

from applications.core.fileManager import deleteFile

from .models import Learn

logger = logging.getLogger(__name__)


@transaction.atomic
def learn__delete(learn_id):
    item = Learn.objects.select_for_update().filter(id=learn_id).first()
    if not item:
        raise ValueError("آموزش یافت نشد")

    # حذف فایل تصویر از دیسک
    if item.photo:
        try:
            deleteFile(item.photo.name)
        except Exception:
            logger.warning("Could not delete photo %s for learn %s", item.photo.name, item.pk)

    item.delete()


# ═══════════════════════════════════════════════════════════
# LEARN — Toggle active
# ═══════════════════════════════════════════════════════════
def learn__toggle_active(learn_id):
    item = Learn.objects.filter(id=learn_id).first()
    if not item:
        raise ValueError("آموزش یافت نشد")
    item.is_active = not item.is_active
    item.save(update_fields=["is_active", "updated_at"])
    return item.is_active