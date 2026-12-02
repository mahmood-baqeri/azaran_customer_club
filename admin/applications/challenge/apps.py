# Path: applications/factor/apps.py

from django.apps import AppConfig


class config(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'applications.challenge'
    label = 'app_challenge'
