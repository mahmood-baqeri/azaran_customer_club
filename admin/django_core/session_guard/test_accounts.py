from types import SimpleNamespace
from django.test import TestCase,override_settings
from .accounts import invalidate,invalid,version,banned
from .models import Block,Visit


class AccountTests(TestCase):
    @override_settings(GUARD_REVOKE=None)
    def test_release_requires_fresh_login(self):
        person = SimpleNamespace(pk=17,get_username=lambda: "sample")
        for key in ("first","second"):
            Visit.objects.create(account="17",key=key,channel="API",ip="192.0.2.3")
        old = version(17)
        block = Block.objects.create(target="uid:17",actor="1",reason="test")
        invalidate(person)
        self.assertTrue(banned(17))
        self.assertTrue(invalid(17,version(17)))
        self.assertFalse(Visit.objects.filter(account="17",ended=None).exists())
        self.assertFalse(invalid(18,0))
        block.delete()
        self.assertTrue(invalid(17,old))
        self.assertFalse(invalid(17,version(17)))
