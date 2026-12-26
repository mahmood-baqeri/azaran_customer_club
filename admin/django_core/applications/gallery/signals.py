from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Gallery


@receiver(post_save, sender=settings.AUTH_USER_MODEL, dispatch_uid="gallery_sync_user_nature")
def sync_gallery_user_nature(sender, instance, created, update_fields=None, using="default", **kwargs):
    if created or (update_fields is not None and "nature" not in update_fields):
        return
    Gallery.objects.using(using).filter(user_id=instance.pk).exclude(
        user_nature=instance.nature,
    ).update(user_nature=instance.nature)
