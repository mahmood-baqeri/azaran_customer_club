# Path: applications/gallery/repositories.py

# applications/gallery/repositories.py

import logging

from django.db import transaction

from applications.core.fileManager import deleteFile

from .models import Gallery

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# GALLERY — Store
# ═══════════════════════════════════════════════════════════
@transaction.atomic
def gallery__store(cleaned, item=None):
    """ذخیره/به‌روزرسانی پست گالری. photo فقط اگر جدید داده شد جایگزین می‌شود."""
    if not cleaned:
        raise ValueError("cleaned data required")

    if item is None:
        item = Gallery(
            user=cleaned["user"],
            caption=cleaned.get("caption"),
            location=cleaned.get("location"),
            status=Gallery.Status.PENDING,
        )
    else:
        item.caption = cleaned.get("caption")
        item.location = cleaned.get("location")

    item.province = cleaned["province"]
    item.city = cleaned["city"]

    new_photo = cleaned.get("photo")
    if new_photo:
        if item.pk and item.photo:
            old_name = item.photo.name
            transaction.on_commit(lambda: deleteFile(old_name), robust=True)
        item.photo = new_photo
    item.save()
    return item


@transaction.atomic
def gallery__delete(gallery_id):
    item = Gallery.objects.select_for_update().filter(id=gallery_id).first()
    if not item:
        raise ValueError("پست گالری یافت نشد")

    if item.status == Gallery.Status.APPROVED:
        raise ValueError("ابتدا عکس را از انتشار خارج کنید.")
    if item.photo:
        name = item.photo.name
        transaction.on_commit(lambda: deleteFile(name), robust=True)
    item.delete()
