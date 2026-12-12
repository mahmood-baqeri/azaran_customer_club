import sys
from pathlib import Path


ADMIN_DIR = Path(__file__).resolve().parents[2]
if str(ADMIN_DIR) not in sys.path:
    sys.path.insert(0, str(ADMIN_DIR))

# Path: config/__init__.py

from .celery import app as celery_app

__all__ = ('celery_app',)