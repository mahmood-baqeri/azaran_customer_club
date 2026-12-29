from datetime import timedelta
from types import SimpleNamespace
from django.test import TestCase
from django.utils import timezone
from applications.user.models import User
from .models import Notification
from .panel import Announcement, filtered
from .repositories import notification__store, notification__send
from .services import mark_as_read, dismiss


class AnnouncementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.bulk_create([
            User(username="seller", nature="seller", mobile="09111111111", referral_code="AA1234"),
            User(username="executive", nature="executive", mobile="09222222222", referral_code="BB1234"),
        ])
        cls.seller = User.objects.get(username="seller")
        cls.executive = User.objects.get(username="executive")
        cls.data = dict(title="پیام", body="متن", priority="high", target_type="seller")
        cls.request = SimpleNamespace(user=cls.seller, FILES={})

    def save(self, item=None, **extra):
        f = Announcement(dict(self.data, **extra), item=item)
        self.assertTrue(f.is_valid(), f.errors)
        return notification__store(self.request, f.cleaned_data, item)

    def test_test_and_draft_never_delivered(self):
        item = self.save(action="test", target_type="all")
        self.assertEqual(item.status, "test")
        with self.assertRaises(ValueError):
            notification__send(item)
        self.save(action="draft")
        self.assertFalse(Notification.objects.for_user(self.seller).exists())

    def test_audience_and_badge(self):
        item = notification__send(self.save())
        self.assertEqual(item.total_recipients, 1)
        self.assertFalse(Notification.objects.visible_for_user(self.executive).exists())
        self.assertEqual(Notification.objects.unread_for_user(self.seller).get(), item)
        self.assertTrue(mark_as_read(self.seller, item))
        self.assertFalse(mark_as_read(self.seller, item))
        self.assertFalse(Notification.objects.unread_for_user(self.seller).exists())
        dismiss(self.seller, item)
        self.assertFalse(Notification.objects.visible_for_user(self.seller).exists())

    def test_switch_from_individual_to_group(self):
        item = self.save(target_type="user", target_users=[self.seller.pk])
        self.assertEqual(filtered({"q":self.seller.mobile}).get(), item)
        item = self.save(item, target_type="executive")
        self.assertFalse(item.targets.exists())
        notification__send(item)
        self.assertEqual(Notification.objects.for_user(self.executive).get(), item)
        self.assertFalse(Notification.objects.for_user(self.seller).exists())

    def test_multiple_and_repeat_send(self):
        item = self.save(target_type="users", target_users=[self.seller.pk, self.executive.pk])
        notification__send(item)
        self.assertEqual(item.total_recipients, 2)
        with self.assertRaises(ValueError):
            notification__send(item)

    def test_invalid_or_expired(self):
        self.assertFalse(Announcement(dict(self.data, target_type="user")).is_valid())
        self.assertFalse(Announcement(dict(self.data, body="  ")).is_valid())
        item = self.save()
        item.expires_at = timezone.now() - timedelta(days=1)
        with self.assertRaises(ValueError):
            notification__send(item)
