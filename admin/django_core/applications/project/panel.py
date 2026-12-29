from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from applications.core.review_panel import normalize, selected_owner, validate_upload
from .clean_data import project__clean__data, colleague__clean__data
from .models import Attachment, Project
from .repositories import project__store, project__add_colleague, project__upload_attachment
from .services import ProjectError, _PROJECT_PHOTO_TYPES, _valid_project_photos


def photo_fields(project):
    existing = {item.type: item for item in project.attachments.all()} if project else {}
    return [(key, key.label, existing.get(key)) for key in (*_PROJECT_PHOTO_TYPES, Attachment.FileType.Invoice)]


@transaction.atomic
def save_project(request, item):
    values = normalize(request.POST, "completion_at")
    if item:
        item = get_object_or_404(Project.objects.select_for_update(), pk=item.pk, status="pending")
        owner = item.user
    else:
        owner = selected_owner(values, True)
        if not owner:
            raise ProjectError("مجری فعال را انتخاب کنید.")
    clean, errors = project__clean__data(values, current_project=item)
    if errors:
        raise ProjectError("، ".join(errors))
    if not clean["unit_count"] or not clean["completion_at"] or not clean["address"]:
        raise ProjectError("تعداد واحد، تاریخ پایان و نشانی محل اجرا الزامی است.")
    clean["completion_at"] = timezone.make_aware(clean["completion_at"])
    if clean["completion_at"] > timezone.now():
        raise ProjectError("تاریخ اتمام پروژه نمی‌تواند در آینده باشد.")
    if not any(clean[k] for k in ("number_water_taps","number_gas_taps","number_connections","pipe_length")):
        raise ProjectError("حداقل یک محصول مصرفی وارد کنید.")
    if Project.objects.filter(user=owner, title=clean["title"], address=clean["address"]).exclude(pk=getattr(item, "pk", None)).exists():
        raise ProjectError("این پروژه قبلاً برای همین مجری ثبت شده است.")
    photos = set(_valid_project_photos(item).values_list("type", flat=True)) if item else set()
    uploads = {}
    for kind in (*_PROJECT_PHOTO_TYPES, Attachment.FileType.Invoice):
        upload = request.FILES.get(kind)
        if upload is not None:
            validate_upload(upload, pdf=kind == Attachment.FileType.Invoice, limit=20)
            uploads[kind] = upload
            if kind in _PROJECT_PHOTO_TYPES:
                photos.add(kind)
    if len(photos) < 3:
        raise ProjectError("از چهار جایگاه تصویر، حداقل سه تصویر پروژه لازم است. فاکتور اختیاری است.")
    project = project__store(clean, user=owner, item=item)
    if values.get("user_mobile") or values.get("percent"):
        colleague, errors = colleague__clean__data(values)
        if errors:
            raise ProjectError("، ".join(errors))
        project__add_colleague(project.pk, values["user_mobile"], colleague["percent"], as_admin=True)
    for kind, upload in uploads.items():
        project__upload_attachment(project.pk, request.user, file_type=kind, upload=upload,
                                   file_size=upload.size, mime_type=upload.content_type or "", as_admin=True)
    return project
