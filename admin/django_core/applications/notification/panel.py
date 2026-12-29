from django import forms
from django.db.models import Exists, OuterRef, Q, Value
from django.db.models.functions import Concat
from django.utils import timezone

from applications.user.member_panel import digits, parse_date
from applications.user.models import User
from .models import Notification, NotificationTarget


def members():
    return User.objects.filter(is_active=True, deleted_at__isnull=True).exclude(nature="manager")


def named(rows, query):
    return rows.alias(name_for_search=Concat("first_name", Value(" "), "last_name")).filter(
        Q(name_for_search__icontains=query) | Q(mobile__icontains=query) | Q(referral_code__icontains=query))


def filtered(params):
    rows = Notification.objects.select_related("created_by")
    query = digits(params.get("q", "").strip())[:200]
    if query:
        recipients = NotificationTarget.objects.filter(
            notification_id=OuterRef("pk"), user__in=named(User.objects.all(), query))
        match = (Q(title__icontains=query) | Q(body__icontains=query) | Q(Exists(recipients))
                 | Q(target_type__in=[k for k, label in Notification.TargetType.choices if query in label]))
        if query.isdecimal() and len(query) <= 18:
            match |= Q(pk=int(query))
        rows = rows.filter(match)
    for field in ("status", "target_type", "priority", "notification_type"):
        value = params.get(field)
        if value in dict(Notification._meta.get_field(field).choices):
            rows = rows.filter(**{field:value})
    for key in ("created", "sent"):
        for suffix, op in (("from","gte"),("to","lte")):
            value = params.get(f"{key}_{suffix}")
            if value:
                try:
                    bound = parse_date(value)
                except (ValueError,TypeError,OverflowError):
                    return rows.none()
                rows = rows.filter(**{f"{key}_at__date__{op}":bound})
    order = {"asc":"created_at", "sent_desc":"-sent_at"}.get(params.get("sort"), "-created_at")
    return rows.order_by(order, "-pk")


def date_field(label):
    return forms.DateTimeField(label=label, required=False, widget=forms.DateTimeInput(
        format="%Y-%m-%dT%H:%M", attrs={"type":"datetime-local"}))


class Announcement(forms.Form):
    title = forms.CharField(label="عنوان", max_length=200)
    target_type = forms.ChoiceField(label="گیرنده", choices=[
        ("", "انتخاب گیرنده"), ("all", "همه اعضا"), ("executive", "مجریان"),
        ("seller", "فروشندگان"), ("user", "عضو مشخص"), ("users", "چند عضو")])
    target_users = forms.ModelMultipleChoiceField(queryset=members(),required=False)
    priority = forms.ChoiceField(label="اولویت", choices=Notification.Priority.choices, initial="normal")
    body = forms.CharField(label="متن اعلان",widget=forms.Textarea(attrs={"rows":4}))
    notification_type = forms.ChoiceField(label="نوع اعلان", choices=Notification.NotificationType.choices,
                                          initial="system", required=False)
    image = forms.ImageField(label="تصویر",required=False,widget=forms.FileInput(attrs={"accept":"image/*"}))
    action_type = forms.CharField(label="نوع اقدام",max_length=32,required=False)
    action_url = forms.CharField(label="لینک اقدام",max_length=500,required=False)
    scheduled_at = date_field("تاریخ برنامه‌ریزی")
    expires_at = date_field("پایان اعتبار")
    revision = forms.CharField(widget=forms.HiddenInput,required=False)

    def __init__(self, data=None, files=None, *, item=None):
        initial = {}
        if item:
            initial = {k:getattr(item,k) for k in self.base_fields if k not in ("revision","target_users","image")}
            initial["revision"] = item.updated_at.isoformat()
        super().__init__(data,files,initial=initial)

    def clean_target_users(self):
        return list(self.cleaned_data["target_users"])

    def clean(self):
        data = super().clean()
        data["notification_type"] = data.get("notification_type") or "system"
        users = data.get("target_users", [])
        kind = data.get("target_type")
        if kind in ("user","users") and not users:
            self.add_error("target_users","عضو را جست‌وجو و از فهرست انتخاب کنید.")
        elif kind == "user" and len(users) != 1:
            self.add_error("target_users","فقط یک عضو انتخاب کنید.")
        elif kind not in ("user","users") and users:
            self.add_error("target_users","برای گروه، عضو جداگانه انتخاب نکنید.")
        data["target_user_ids"] = [u.pk for u in users]
        data["test"] = self.data.get("action") == "test"
        if data.get("scheduled_at") and data["test"]:
            self.add_error("scheduled_at","برای ارسال آزمایشی زمان برنامه‌ریزی را خالی بگذارید.")
        if data.get("expires_at") and data["expires_at"] <= (data.get("scheduled_at") or timezone.now()):
            self.add_error("expires_at","پایان اعتبار باید بعد از زمان ارسال باشد.")
        return data
