"""ASGI entry point for running the Customer Club API independently."""
import os

import django


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from fastapi_core.main import app as application
