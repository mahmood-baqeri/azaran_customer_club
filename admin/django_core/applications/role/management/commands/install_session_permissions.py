from django.core.management.base import BaseCommand
from django.db import transaction
from applications.role.models import Actions


class Command(BaseCommand):
    help = "Register session security actions without modifying existing roles"

    @transaction.atomic
    def handle(self, **options):
        for action, title in [
            ("SessionRead","مشاهده نشست‌ها و هشدارهای امنیتی"),
            ("SessionBlock","مسدودسازی و رفع مسدودیت نشست و IP و بررسی هشدار"),
            ("SessionAccount","مسدودسازی حساب و قطع همه نشست‌ها و رفع بن حساب"),
            ("SessionSettings","تنظیمات امنیت نشست‌ها"),
        ]:
            obj,created = Actions.objects.get_or_create(action=action,defaults={"title":title,"model":"Log"})
            self.stdout.write(f"{action} {obj.pk} {'created' if created else 'exists'}")
