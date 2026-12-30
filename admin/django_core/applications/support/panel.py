"""Manager ticket list, filters and atomic conversations."""
from pathlib import Path
from uuid import uuid4

import filetype
from PIL import Image
from django import forms
from django.db import transaction
from django.db.models import Case, Count, Exists, OuterRef, Q, Value, When
from django.db.models.functions import Concat
from django.shortcuts import get_object_or_404

from applications.user.member_panel import digits, parse_date
from applications.core.panel_queries import day_bound
from django.db.models.functions import Coalesce
from django.db.models import Subquery
from applications.user.models import User
from .models import Support, SupportMessage
from .repositories import VALID_TRANSITIONS, support__close, support__send_admin_message


def members():
    return User.objects.filter(deleted_at__isnull=True, is_active=True).exclude(nature="manager")


def search_people(qs, term):
    return qs.alias(person=Concat("first_name", Value(" "), "last_name")).filter(
        Q(person__icontains=term) | Q(**{"mobile__icontains":term})
        | Q(**{"referral_code__icontains":term}))


class Filters(forms.Form):
    category = forms.ChoiceField(label="دسته‌بندی", choices=[("", "همه"), *Support.Category.choices], required=False)
    priority = forms.ChoiceField(label="اولویت", choices=[("", "همه"), *Support.Priority.choices], required=False)
    has_unread = forms.ChoiceField(label="خوانده شدن", required=False,
        choices=[("", "همه"), ("0", "خوانده شده"), ("1", "خوانده نشده")])
    start = forms.CharField(label="آخرین پیام از", required=False, max_length=10,
                            widget=forms.TextInput(attrs={"placeholder":"۱۴۰۵/۰۹/۰۱"}))
    end = forms.CharField(label="تا تاریخ", required=False, max_length=10,
                          widget=forms.TextInput(attrs={"placeholder":"۱۴۰۵/۰۹/۳۰"}))
    sort = forms.ChoiceField(label="مرتب‌سازی", required=False, choices=[
        ("last_desc","جدیدترین"), ("last_asc","قدیمی‌ترین"), ("urgent","فوری‌ها ابتدا"),
        ("created_desc","جدیدترین ثبت"), ("created_asc","قدیمی‌ترین ثبت")])
    count = forms.ChoiceField(label="تعداد در صفحه", required=False,
                             choices=[("20","۲۰"), ("5","۵"), ("10","۱۰"), ("50","۵۰")])

    def clean(self):
        data = super().clean()
        for key in ("start", "end"):
            if data.get(key):
                try:
                    data[key] = parse_date(data[key])
                except (ValueError, OverflowError, TypeError):
                    self.add_error(key, "تاریخ معتبر وارد کنید.")
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            self.add_error("end", "تاریخ پایان نباید قبل از شروع باشد.")
        return data


def listing(params):
    raw = params.copy()
    for old, new in (("created_from","start"), ("created_to","end")):
        if raw.get(old) and not raw.get(new):
            raw[new] = raw[old]
    filters = Filters(raw)
    valid = filters.is_valid()
    data = filters.cleaned_data
    query = digits(params.get("q","").strip())[:150]
    messages = SupportMessage.objects.filter(ticket_id=OuterRef("pk"))
    rows = Support.objects.select_related("user").annotate(
        unread=Exists(messages.filter(is_admin_reply=False, is_read=False)))
    if not valid:
        rows = rows.none()
    if query:
        match = Q(subject__icontains=query) | Q(Exists(messages.filter(text__icontains=query)))
        match |= Q(user_id__in=search_people(User.objects.all(), query).order_by().values("pk"))
        if query.isdecimal() and len(query) <= 18:
            match |= Q(pk=int(query))
        rows = rows.filter(match)
    chips = []
    for key, value in data.items():
        if not value or key == "count" or (key == "sort" and value == "last_desc"):
            continue
        if key in ("start","end"):
            rows = day_bound(rows, "last_message_at", value, end=key == "end")
            chips.append(filters.fields[key].label+" "+raw[key])
        else:
            chips.append(dict(filters.fields[key].choices)[value])
            if key == "has_unread":
                rows = rows.filter(unread=value=="1")
            elif key != "sort":
                rows = rows.filter(**{key:value})
    status = params.get("status","")
    if status not in Support.Status.values:
        status = ""
    counts = dict(rows.order_by().values_list("status").annotate(total=Count("pk")))
    tabs = [(key,title,counts.get(key,0)) for key,title in Support.Status.choices]
    if status:
        rows = rows.filter(status=status)
    order = {"last_asc":("last_message_at","pk"),"created_desc":("-created_at","-pk"),
             "created_asc":("created_at","pk"),
             "urgent":(Case(When(priority="urgent",then=0),default=1),"-last_message_at","-pk")}
    message_counts = messages.order_by().values("ticket_id").annotate(n=Count("pk"))
    rows = rows.annotate(msg_count=Coalesce(Subquery(message_counts.values("n")), 0)).order_by(*order.get(data.get("sort"),("-last_message_at","-pk")))
    return rows, dict(filters=filters, chips=chips, tabs=tabs, state=status,
                      matched=counts.get(status, 0) if status else sum(counts.values()),
                      size=int(data.get("count") or 20), query=query)


class MessageForm(forms.Form):
    require_text = False
    text = forms.CharField(label="متن پیام", max_length=5000, required=False,
                           widget=forms.Textarea(attrs={"rows":3}))
    file = forms.FileField(label="پیوست اختیاری", required=False,
        error_messages={"empty":"فایل انتخاب‌شده خالی است."},
        widget=forms.FileInput(attrs={"accept":".jpg,.jpeg,.png,.gif,.webp,.pdf"}))

    def clean_file(self):
        upload = self.cleaned_data.get("file")
        if not upload:
            return None
        if upload.size > 5*1024*1024:
            raise forms.ValidationError("حداکثر حجم پیوست ۵ مگابایت است.")
        ext = Path(upload.name).suffix.lower().lstrip(".")
        ext = "jpg" if ext == "jpeg" else ext
        try:
            kind = filetype.guess(upload.read(4096))
            if not kind or ext not in ("jpg","png","webp","gif","pdf") or kind.extension != ext:
                raise forms.ValidationError("فقط تصویر معتبر یا PDF انتخاب کنید.")
            if ext != "pdf":
                upload.seek(0)
                with Image.open(upload) as image:
                    image.verify()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            raise forms.ValidationError("تصویر پیوست معتبر نیست.")
        finally:
            upload.seek(0)
        upload.name = f"{uuid4().hex}.{ext}"
        return upload

    def clean(self):
        data = super().clean()
        if not data.get("text") and (self.require_text or self.data.get("action")=="send" or self.files):
            if "text" not in self.errors:
                self.add_error("text", "متن پیام را وارد کنید.")
        return data


class NewTicket(MessageForm):
    require_text = True
    user = forms.ModelChoiceField(label="عضو", queryset=members(), widget=forms.HiddenInput(),
                                  error_messages={"required":"عضو را انتخاب کنید."})
    category = forms.ChoiceField(label="دسته‌بندی", choices=[("", "انتخاب دسته"), *Support.Category.choices])
    priority = forms.ChoiceField(label="اولویت", choices=Support.Priority.choices, initial="normal")
    subject = forms.CharField(label="موضوع", max_length=255)

    @transaction.atomic
    def create(self, sender):
        data = self.cleaned_data
        ticket = Support.objects.create(**{key:data[key] for key in ("user","category","priority","subject")})
        SupportMessage.objects.create(ticket=ticket, sender=sender, text=data["text"],
                                      file=data.get("file"), is_admin_reply=True)
        # A first outbound message opens a ticket. Subsequent replies move it to in_progress.
        Support.objects.filter(pk=ticket.pk).update(status=Support.Status.OPEN)
        return ticket


class Conversation(MessageForm):
    status = forms.ChoiceField(label="وضعیت")
    priority = forms.ChoiceField(label="اولویت", choices=Support.Priority.choices)
    reason = forms.CharField(label="دلیل بستن (اختیاری)", max_length=2000, required=False)
    revision = forms.CharField(widget=forms.HiddenInput())

    def __init__(self, ticket, *args, **kwargs):
        super().__init__(*args, initial={"status":ticket.status, "priority":ticket.priority,
                                          "revision":revision(ticket)}, **kwargs)
        self.fields["status"].choices = [(k,v) for k,v in Support.Status.choices
            if k == ticket.status or k in VALID_TRANSITIONS[ticket.status]]
        self.fields["text"].label = "پاسخ پشتیبانی"


def revision(ticket):
    return f"{ticket.updated_at.isoformat()}:{ticket.last_message_at.isoformat()}"


@transaction.atomic
def apply_reply(ticket_id, sender, data):
    ticket = get_object_or_404(Support.objects.select_for_update(), pk=ticket_id)
    status = data["status"]
    if ticket.status == Support.Status.CLOSED:
        raise ValueError("این تیکت بسته شده است.")
    if data["revision"] != revision(ticket):
        raise ValueError("گفت‌وگو تغییر کرده است. پیام‌ها را دوباره بررسی کنید.")
    if status != ticket.status and status not in VALID_TRANSITIONS[ticket.status]:
        raise ValueError("تغییر وضعیت مجاز نیست.")
    ticket.priority = data["priority"]
    if status != Support.Status.CLOSED:
        ticket.status = status
    ticket.save(update_fields=["priority","status","updated_at"])
    if data["text"]:
        support__send_admin_message(ticket.pk, sender, data["text"], data.get("file"))
    if status == Support.Status.CLOSED:
        support__close(ticket.pk, sender, data.get("reason"))

class EditTicket(forms.ModelForm):
    class Meta:
        model = Support
        fields = ["subject", "category", "priority"]
