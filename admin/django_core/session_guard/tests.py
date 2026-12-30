from django.test import TestCase, RequestFactory, override_settings
from django.http import HttpResponse
from django.utils.timezone import now
from datetime import timedelta
from types import SimpleNamespace
from .engine import Guard,address,fingerprint
from .models import Visit,Policy,Event,Block
from .middleware import SessionGate
from .views import index


@override_settings(GUARD_ACCESS=None,GUARD_BASE="session_guard/base.html")
class SecurityTests(TestCase):
    def setUp(self):
        self.rf = RequestFactory()
        self.staff = SimpleNamespace(pk=1,is_authenticated=True,is_superuser=True,nature="user",role_ids=[])
        self.g = Guard("192.0.2.1","Browser")
        self.g.touch("Django",fingerprint("django","own"),"1")

    def req(self,data=None,tab="sessions"):
        url = "/?tab="+tab
        request = self.rf.get(url) if data is None else self.rf.post(url,data)
        if data is not None:
            from django.middleware.csrf import get_token
            from django.conf import settings
            request.META[settings.CSRF_HEADER_NAME]=get_token(request)
            request.COOKIES[settings.CSRF_COOKIE_NAME]=request.META["CSRF_COOKIE"]
        request.user=self.staff
        request.session_guard=self.g
        request.session=SimpleNamespace(session_key="own")
        return request

    def test_django_block_before_auth(self):
        from django.conf import settings
        gate=SessionGate(lambda r:self.fail("reached auth"))
        req=self.rf.get("/")
        req.COOKIES[settings.SESSION_COOKIE_NAME]="own"
        Block.objects.create(target="sid:"+self.g.visit.key)
        self.assertEqual(gate(req).status_code,403)
        Block.objects.create(target="ip:127.0.0.1")
        self.assertEqual(gate(self.rf.get("/")).status_code,403)

    def test_signals(self):
        Policy.objects.create(pk=1,failures=2,rate=2,denied=2)
        guard=Guard("192.0.2.2","New")
        guard.touch("Django",self.g.visit.key)
        for _ in range(3):
            guard.count()
            guard.finish(403,True)
        self.assertEqual(Event.objects.filter(alert=True).count(),5)
        self.assertFalse(guard.blocked())
        Policy.objects.update(rate=0,failures=0,ip_change=False,agent_change=False,denied=0)
        guard=Guard("192.0.2.3","Other")
        guard.touch("Django",self.g.visit.key)
        guard.count()
        guard.finish(403,True)
        self.assertEqual(Event.objects.filter(alert=True).count(),5)

    def test_proxy(self):
        self.assertEqual(address("192.0.2.1","203.0.113.5"),"192.0.2.1")
        with override_settings(GUARD_PROXIES=["10.0.0.0/8"]):
            self.assertEqual(address("10.0.0.2","1.1.1.1, 192.0.2.1, 10.0.0.1"),"192.0.2.1")
        self.assertEqual(address("::ffff:192.0.2.1"),"192.0.2.1")

    @override_settings(TEMPLATES=[{"BACKEND":"django.template.backends.django.DjangoTemplates","APP_DIRS":True}])
    def test_management(self):
        for tab in ("sessions","alerts","history","rules","blocks"):
            self.assertEqual(index(self.req(tab=tab)).status_code,200)
        data=dict(reason="test",hours=1,action="ip",ip=self.g.ip)
        index(self.req(data))
        index(self.req(dict(data,action="sid",id=self.g.visit.pk)))
        self.assertFalse(Block.objects.exists())
        data["ip"]="192.0.2.5"
        self.assertEqual(index(self.req(data)).status_code,302)
        other=Guard(data["ip"],"")
        self.assertTrue(other.blocked())
        self.assertEqual(index(self.req(dict(action="free",id=Block.objects.get().pk))).status_code,302)
        self.assertFalse(other.blocked())
        other.touch("API",fingerprint("api","test"))
        index(self.req(dict(data,action="sid",id=other.visit.pk)))
        self.assertTrue(other.blocked([other.visit.key]))
        Block.objects.update(until=now()-timedelta(minutes=1))
        self.assertFalse(other.blocked([other.visit.key]))

    def test_no_permission(self):
        from django.core.exceptions import PermissionDenied
        self.staff.is_superuser=False
        with self.assertRaises(PermissionDenied):
            index(self.req())




