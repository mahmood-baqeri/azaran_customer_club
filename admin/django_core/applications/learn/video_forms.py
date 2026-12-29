from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError

from .models import Learn, LearnCategory


class CategoryForm(forms.ModelForm):
    class Meta:
        model = LearnCategory
        fields = ("title", "is_active")
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class VideoForm(forms.ModelForm):
    video = forms.FileField(
        label="فایل ویدیو", required=False,
        widget=forms.FileInput(attrs={"class": "form-control", "accept": ".mp4,.webm,video/mp4,video/webm"}),
    )

    class Meta:
        model = Learn
        fields = ("title", "audience", "category", "video", "is_active")
        widgets = {
            "category": forms.Select(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input m-0 flex-shrink-0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].required = True
        self.fields["title"].error_messages["required"] = "عنوان آموزش را وارد کنید."
        self.fields["category"].error_messages["required"] = "دستهٔ آموزش را انتخاب کنید."
        self.fields["audience"].error_messages["required"] = "مخاطب آموزش را انتخاب کنید."

    def clean_video(self):
        uploaded = self.files.get("video")
        if not uploaded:
            if self.instance.video:
                return self.instance.video
            raise ValidationError("فایل ویدیو را انتخاب کنید.")
        extension = Path(uploaded.name).suffix.lower()
        header = uploaded.read(64)
        uploaded.seek(0)
        if not (
            (extension == ".mp4" and header[4:8] == b"ftyp")
            or (extension == ".webm" and header.startswith(b"\x1a\x45\xdf\xa3") and b"webm" in header)
        ):
            raise ValidationError("یک فایل معتبر MP4 یا WebM بارگذاری کنید.")
        return uploaded
