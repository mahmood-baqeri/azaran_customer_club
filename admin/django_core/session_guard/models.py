from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.timezone import now


class Policy(models.Model):
    failures = models.PositiveIntegerField("ورود ناموفق در ۱۰ دقیقه از یک IP", default=5, validators=[MaxValueValidator(10000)])
    rate = models.PositiveIntegerField("درخواست در یک دقیقه از یک IP", default=180, validators=[MaxValueValidator(100000)])
    denied = models.PositiveIntegerField("پاسخ ۴۰۳ در ۵ دقیقه از یک IP", default=8, validators=[MaxValueValidator(10000)])
    ip_change = models.BooleanField("تغییر IP همان نشست", default=True)
    agent_change = models.BooleanField("تغییر مرورگر همان نشست", default=True)
    blocked = models.BooleanField("تلاش برای استفاده از IP یا نشست مسدود", default=True)


class Visit(models.Model):
    key = models.CharField(max_length=64, unique=True)
    channel = models.CharField(max_length=12)
    account = models.CharField(max_length=180, blank=True, db_index=True)
    ip = models.GenericIPAddressField(db_index=True)
    agent = models.CharField(max_length=250, blank=True)
    started = models.DateTimeField(default=now)
    seen = models.DateTimeField(default=now, db_index=True)
    ended = models.DateTimeField(null=True)
    requests = models.PositiveBigIntegerField(default=1)


class AccountEpoch(models.Model):
    account = models.CharField(max_length=180,unique=True)
    generation = models.PositiveBigIntegerField(default=0)


class Block(models.Model):
    target = models.CharField(max_length=70, unique=True)
    reason = models.CharField(max_length=250)
    actor = models.CharField(max_length=100)
    created = models.DateTimeField(default=now)
    until = models.DateTimeField(null=True)


class Event(models.Model):
    visit = models.ForeignKey(Visit, null=True, on_delete=models.SET_NULL)
    ip = models.GenericIPAddressField(db_index=True)
    created = models.DateTimeField(default=now, db_index=True)
    message = models.CharField(max_length=500)
    alert = models.BooleanField(default=False)
    acknowledged = models.CharField(max_length=100, blank=True)

    class Meta:
        indexes = [models.Index(fields=["alert","acknowledged","-created"],name="guard_alert_idx")]


class Counter(models.Model):
    key = models.CharField(max_length=100, unique=True)
    start = models.DateTimeField()
    hits = models.PositiveIntegerField(default=1)
