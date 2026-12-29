from datetime import datetime
from django import forms
from django.utils import timezone
from applications.user.member_panel import digits, jalali, parse_date
from applications.user.models import User
from .models import Visit


class VisitForm(forms.Form):
    title = forms.CharField(label="عنوان", max_length=200)
    date = forms.CharField(label="تاریخ شمسی", max_length=10,
                           widget=forms.TextInput(attrs={"placeholder":"۱۴۰۵/۱۰/۲۰", "dir":"ltr"}))
    hour = forms.TimeField(label="ساعت", initial="09:00", widget=forms.TimeInput(attrs={"type":"time"}))
    capacity = forms.IntegerField(label="ظرفیت (نفر)", min_value=1, max_value=2147483647,
        widget=forms.TextInput(attrs={"inputmode":"numeric"}))
    is_active = forms.BooleanField(label="بازدید فعال باشد", required=False, initial=True)
    unlimited = forms.BooleanField(label="ظرفیت نامحدود", required=False)

    def __init__(self, data=None, item=None):
        self.item = item
        initial = {}
        if item:
            initial = dict(title=item.title, date=jalali(item.date),
                hour=timezone.localtime(item.date).strftime("%H:%M") if item.date else "09:00",
                capacity=item.capacity, unlimited=item.capacity is None, is_active=item.is_active)
        if data is not None:
            data = data.copy()
            data["capacity"] = "" if data.get("unlimited") else digits(data.get("capacity",""))
            data["hour"] = digits(data.get("hour",""))
        super().__init__(data,initial=initial)
        self.fields["capacity"].required = False

    def clean_date(self):
        try:
            return parse_date(self.cleaned_data["date"])
        except (ValueError,TypeError,OverflowError):
            raise forms.ValidationError("تاریخ معتبر وارد کنید.")

    def clean(self):
        data = super().clean()
        if not data.get("unlimited") and "capacity" in data and data["capacity"] is None:
            self.add_error("capacity","ظرفیت را وارد کنید یا گزینهٔ نامحدود را انتخاب کنید.")
        if data.get("date") and data.get("hour"):
            value = timezone.make_aware(datetime.combine(data["date"],data["hour"]))
            original = self.item.date if self.item else None
            if original and original.replace(second=0,microsecond=0)==value:
                value = original
            elif value <= timezone.now():
                self.add_error("date","تاریخ و ساعت بازدید باید در آینده باشد.")
            data["date"] = value
        return data


class ReservationForm(forms.Form):
    visit = forms.ModelChoiceField(label="بازدید", queryset=Visit.objects.none())
    mobile = forms.CharField(label="موبایل عضو",max_length=11,widget=forms.TextInput(attrs={"inputmode":"tel"}))
    have_companion = forms.BooleanField(label="همراه دارد",required=False)
    companion_name = forms.CharField(label="نام همراه",max_length=255,required=False)
    companion_family = forms.CharField(label="نام خانوادگی همراه",max_length=255,required=False)
    companion_mobile = forms.CharField(label="موبایل همراه",max_length=11,required=False)

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        field = self.fields["visit"]
        field.queryset = Visit.objects.filter(is_active=True,date__gt=timezone.now()).order_by("date")
        field.label_from_instance = lambda v: f"{v.title} · {jalali(v.date)} {timezone.localtime(v.date):%H:%M}"

    def clean_mobile(self):
        mobile = digits(self.cleaned_data["mobile"])
        member = User.objects.filter(is_active=True,deleted_at__isnull=True,mobile=mobile).first()
        if not member:
            raise forms.ValidationError("عضو فعالی با این شماره پیدا نشد.")
        self.cleaned_data["user"] = member
        return mobile

    def clean(self):
        data = super().clean()
        if data.get("have_companion"):
            for key in ("companion_name","companion_family","companion_mobile"):
                if not data.get(key):
                    self.add_error(key,"این فیلد الزامی است.")
            if data.get("companion_mobile"):
                number = digits(data["companion_mobile"])
                if not (number.startswith("09") and len(number)==11 and number.isdecimal()):
                    self.add_error("companion_mobile","موبایل همراه معتبر نیست.")
                data["companion_mobile"] = number
        else:
            data.update(companion_name=None,companion_family=None,companion_mobile=None)
        return data
