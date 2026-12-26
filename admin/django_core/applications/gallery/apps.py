# Path: applications/gallery/apps.py

from django.apps import AppConfig


class config(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'applications.gallery'
    label = 'app_gallery'

    def ready(self):
        import applications.gallery.signals
