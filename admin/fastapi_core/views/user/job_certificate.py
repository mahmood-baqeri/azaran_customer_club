# Path: fastapi_core/views/user/job_certificate.py

# admin/fastapi_core/views/user/user_job_certificate.py

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from django.db import transaction
from uuid import uuid4
from starlette.datastructures import UploadFile
from PIL import Image, UnidentifiedImageError

from fastapi_core.views.user.helper import get_current_user
from applications.user.models import User, JobCertificate
from fastapi_core.conf.dependencyRequest import DependencyDataRequest
from fastapi_core.conf.response import success_response, error_response
from fastapi_core.conf.fileManager import get_file_size, get_file_url, handle_save_file

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 مگابایت


# =========================================================
# سریالایزر
# =========================================================
def job_certificate_serialize(cert):
    if not cert:
        return None
    return {
        "id": cert.id,
        "type": cert.type,
        "type_display": cert.get_type_display(),
        "file": get_file_url(cert.file),
        "file_size": cert.file_size,
        "file_type": cert.file_type,
        "is_verified": cert.is_verified,
        "status": cert.review_status,
        "rejection_reason": cert.rejection_reason,
        "verified_at": cert.verified_at.isoformat() if cert.verified_at else None,
        "can_edit": not cert.is_verified,
        "created_at": cert.created_at.isoformat() if cert.created_at else None,
    }


# =========================================================
# دریافت همه مدارک کاربر
# =========================================================
@router.get("/profile/job-certificates/") # تغییر نام به جمع
async def get_job_certificates(user: User = Depends(get_current_user)):
    certs = await async_get_job_certificates(user)
    data = await database_sync_to_async(lambda: [job_certificate_serialize(c) for c in certs])()
    return JSONResponse({"status": "Success", "message": "مدارک شغلی", "data": data, "help_data": {}})


# =========================================================
# آپلود یا جایگزینی مدرک
# =========================================================
@router.post("/profile/job-certificate/upload/")
async def upload_job_certificate(
    form: dict = Depends(DependencyDataRequest),
    user: User = Depends(get_current_user),
):
    cert_type = form.get("type")
    file = form.get("file")

    if not isinstance(file, UploadFile):
        return error_response("فایل الزامی است", status_code=400)
    if cert_type not in JobCertificate.FileType.values:
        return error_response("نوع مدرک معتبر نیست", status_code=400)
    file_size = get_file_size(file)
    if not 0 < file_size <= MAX_FILE_SIZE:
        return error_response("حجم فایل باید حداکثر ۱۰ مگابایت باشد", status_code=400)

    try:
        cert, err = await async_upsert_job_certificate(user, cert_type, file, file_size)
    except (ValueError, OSError, Image.DecompressionBombError):
        return error_response("فایل باید تصویر معتبر یا PDF باشد", status_code=400)
    if err:
        return error_response(err, status_code=403)

    return success_response(
        "ذخیره شد",
        await database_sync_to_async(job_certificate_serialize)(cert),
    )


# =========================================================
# حذف مدرک (بر اساس نوع)
# =========================================================
@router.delete("/profile/job-certificate/{cert_type}/") # اضافه شدن cert_type به مسیر
async def delete_job_certificate(cert_type: str, user: User = Depends(get_current_user)):
    ok, err = await async_delete_job_certificate(user, cert_type)
    if err:
        return error_response(err, status_code=403)
    if not ok:
        return error_response("یافت نشد", status_code=404)
    return success_response("حذف شد")


# =========================================================
# توابع کمکی پایگاه داده
# =========================================================
@database_sync_to_async
def async_get_job_certificates(user):
    return list(JobCertificate.objects.filter(user=user))


@sync_to_async
@transaction.atomic
def async_upsert_job_certificate(user, cert_type, file, file_size):
    User.objects.select_for_update().only("id").get(pk=user.pk)
    cert = JobCertificate.objects.select_for_update().filter(user=user, type=cert_type).first()
    if cert:
        return None, "برای این نوع، قبلاً مدرک ثبت شده است"

    if file.file.read(5) == b"%PDF-":
        file.filename = f"{uuid4().hex}.pdf"
        mime_type = "application/pdf"
    else:
        file.file.seek(0)
        try:
            image = Image.open(file.file)
            image.verify()
        except UnidentifiedImageError as exc:
            raise ValueError("Invalid image") from exc
        file.filename = f"{uuid4().hex}.png"
        mime_type = "image/webp"
    file.file.seek(0)

    cert = JobCertificate(user=user, type=cert_type)
    cert.file.name = handle_save_file(file)
    cert.file_size = file_size
    cert.file_type = mime_type
    cert.rejection_reason = ""
    cert.is_verified = False
    cert.verified_at = None
    cert.save()
    return cert, None


@sync_to_async
@transaction.atomic
def async_delete_job_certificate(user, cert_type):
    cert = JobCertificate.objects.select_for_update().filter(user=user, type=cert_type).first()
    if not cert:
        return False, None
    if cert.is_verified:
        return False, "این مدرک قبلاً تأیید شده است؛ قابل حذف نیست"
    cert.delete()
    return True, None