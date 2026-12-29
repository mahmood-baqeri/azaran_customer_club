from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from applications.user.models import User
from .models import Visit
from .panel import VisitForm
from .repositories import (visit__store, visit__stats, request__approve, request__reject,
                           request__store, visit__delete)


class VisitPanelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.bulk_create([
            User(username="one",mobile="09111111111",referral_code="AA1234"),
            User(username="two",mobile="09222222222",referral_code="AB1234"),
        ])
        cls.one = User.objects.get(username="one")
        cls.two = User.objects.get(username="two")
        cls.visit = Visit.objects.create(title="خط تولید",capacity=2,date=timezone.now()+timedelta(days=10))

    def reserve(self,user,companion=False):
        return request__store(dict(user=user,visit=self.visit,have_companion=companion,
            companion_name="علی",companion_family="آذر",companion_mobile="09123456789"))

    def test_pending_and_rejected(self):
        req = self.reserve(self.one,True)
        self.assertEqual(visit__stats(self.visit)["remaining"],0)
        with self.assertRaises(ValueError):
            self.reserve(self.two)
        request__reject(req.pk,"لغو")
        self.assertEqual(visit__stats(self.visit)["remaining"],2)

    def test_approved_capacity(self):
        req = self.reserve(self.one,True)
        request__approve(req.pk)
        self.assertEqual(visit__stats(self.visit)["remaining"],0)
        with self.assertRaises(ValueError):
            visit__delete(self.visit.pk)
        with self.assertRaises(ValueError):
            visit__store(dict(capacity=1,is_active=True,date=self.visit.date),self.visit)

    def test_duplicate_and_last_seat(self):
        self.reserve(self.one)
        with self.assertRaises(ValueError):
            self.reserve(self.one)
        with self.assertRaises(ValueError):
            self.reserve(self.two,True)
        self.reserve(self.two)

    def test_persian_date_validation(self):
        data = dict(title="بازدید",hour="09:00",capacity="۲۴",date="۱۴۰۳/۰۷/۳۱")
        self.assertIn("date",VisitForm(data).errors)
        data["date"]="۱۴۷۰/۰۷/۰۸"
        form=VisitForm(data)
        self.assertTrue(form.is_valid(),form.errors)
        self.assertEqual(form.cleaned_data["capacity"],24)

    def test_unlimited_and_inactive(self):
        self.visit.capacity=None
        self.visit.save()
        self.reserve(self.one,True)
        self.assertIsNone(visit__stats(self.visit)["remaining"])
        self.visit.is_active=False
        self.visit.save()
        with self.assertRaises(ValueError):
            self.reserve(self.two)
