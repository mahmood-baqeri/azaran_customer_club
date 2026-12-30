from datetime import timedelta
from ipaddress import ip_address, ip_network
from django.conf import settings
from django.db import transaction
from django.db.models import F,Q
from django.utils.crypto import salted_hmac
from django.utils.timezone import now
from .models import Block, Counter, Event, Policy, Visit


def address(peer, forwarded=""):
    def parse(value):
        a = ip_address(value.strip().split("%")[0])
        return getattr(a, "ipv4_mapped", None) or a
    current = parse(peer)
    trusted = [ip_network(x) for x in getattr(settings,"GUARD_PROXIES",())]
    if trusted and forwarded:
        for hop in reversed(forwarded.split(",")):
            if not any(current in net for net in trusted):
                break
            try:
                current = parse(hop)
            except ValueError:
                break
    return str(current)


def fingerprint(channel, raw):
    return salted_hmac("guard."+channel, raw, algorithm="sha256").hexdigest()


def active():
    return Block.objects.filter(Q(until=None)|Q(until__gt=now()))


@transaction.atomic
def threshold(key, seconds, limit):
    if not limit:
        return False
    stamp = now()
    row, created = Counter.objects.select_for_update().get_or_create(key=key, defaults={"start":stamp})
    if not created:
        if row.start <= stamp-timedelta(seconds=seconds):
            row.start, row.hits = stamp, 1
        else:
            row.hits += 1
        row.save(update_fields=["start","hits"])
    return row.hits == limit


class Guard:
    def __init__(self, ip, agent):
        self.ip, self.agent = ip, agent.replace("\x00","")[:250]
        self.visit = None
        self.policy = None

    def event(self, message, alert=False):
        Event.objects.create(ip=self.ip, visit=self.visit, message=message, alert=alert)

    def blocked(self, keys=()):
        targets = ["ip:"+self.ip]+["sid:"+key for key in keys]
        hit = active().filter(target__in=targets).values_list("target",flat=True).first()
        if hit:
            if hit.startswith("sid:"):
                self.visit = Visit.objects.filter(key=hit[4:]).first()
            if self.rules.blocked and threshold("block:"+hit,300,1):
                self.event("تلاش از آدرس مسدود" if hit.startswith("ip:") else "استفاده از نشست مسدود", True)
        return bool(hit)

    @property
    def rules(self):
        if self.policy is None:
            self.policy = Policy.objects.filter(pk=1).first() or Policy()
        return self.policy

    def count(self):
        if threshold("rate:"+self.ip,60,self.rules.rate):
            self.event("تعداد درخواست از یک IP به حد تعیین‌شده رسید",True)

    def finish(self, status, failed=False, logout=False):
        if failed:
            self.event("ورود ناموفق")
            if threshold("fail:"+self.ip,600,self.rules.failures):
                self.event("تکرار ورود ناموفق",True)
        if status == 403 and threshold("deny:"+self.ip,300,self.rules.denied):
            self.event("تکرار دسترسی غیرمجاز",True)
        if logout and self.visit and Visit.objects.filter(pk=self.visit.pk,ended=None).update(ended=now()):
            self.event("خروج")

    @transaction.atomic
    def touch(self, channel, key, account=""):
        visit, created = Visit.objects.select_for_update().get_or_create(key=key,defaults={
            "channel":channel,"account":account,"ip":self.ip,"agent":self.agent})
        self.visit = visit
        if created:
            self.event("شروع نشست")
            return
        if visit.ip != self.ip and self.rules.ip_change:
            self.event("تغییر IP از "+visit.ip,True)
        if visit.agent != self.agent and self.rules.agent_change:
            self.event("تغییر مشخصات مرورگر",True)
        Visit.objects.filter(pk=visit.pk).update(ip=self.ip,agent=self.agent,seen=now(),
            requests=F("requests")+1,account=account or visit.account)
