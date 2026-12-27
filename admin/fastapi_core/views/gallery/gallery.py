# Path: fastapi_core/views/gallery/gallery.py

# fastapi_core/views/gallery/gallery.py

import logging

from asgiref.sync import sync_to_async
from fastapi import APIRouter, Depends, File, UploadFile
from django.db import transaction
from django.db.models import Count, Exists, OuterRef

from applications.gallery.models import Gallery, GalleryLike
from applications.setting.models import Province, City
from applications.user.models import User
from fastapi_core.conf.dependencyRequest import DependencyDataRequest
from fastapi_core.conf.fileManager import get_file_url, handle_save_file
from fastapi_core.conf.response import error_response, success_response
from fastapi_core.views.user.helper import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


# ═══════════════════════════════════════════════════════════
# Serializers
# ═══════════════════════════════════════════════════════════
def _serialize_gallery(g: Gallery, current_user_id: int, *, full: bool = False) -> dict:
    # محاسبه تعداد لایک‌ها و اینکه آیا کاربر فعلی لایک کرده است یا نه
    likes_count = getattr(g, "_likes_count", None)
    if likes_count is None:
        likes_count = g.likes.count()
    is_liked = getattr(g, "_liked_by_me", None)
    if is_liked is None:
        is_liked = g.likes.filter(user_id=current_user_id).exists()

    data = {
        "id": g.id,
        "photo": get_file_url(g.photo) if g.photo else None,
        "caption": g.caption,
        "location": g.location_display,
        "province": {"id": g.province_id, "name": g.province.name} if g.province_id else None,
        "city": {"id": g.city_id, "name": g.city.name} if g.city_id else None,
        "user_nature": g.user_nature,
        "status": g.status,
        "status_display": g.get_status_display(),
        "created_at": g.created_at.isoformat() if g.created_at else None,
        "likes_count": likes_count,
        "is_liked_by_me": is_liked,
    }

    if full:
        data["user"] = {
            "id": g.user.id,
            "name": g.user.full_name,
            "mobile": g.user.mobile,
        }
    return data


# ═══════════════════════════════════════════════════════════
# ۱. آپلود (ایجاد پست گالری)
# ═══════════════════════════════════════════════════════════
@router.post("/create/")
async def create_gallery_endpoint(
    photo: UploadFile = File(...),
    form: dict = Depends(DependencyDataRequest),
    user: User = Depends(get_current_user),
):
    if not photo:
        return error_response("تصویر الزامی است")

    caption = (form.get("caption") or "").strip()
    if len(caption.split()) > 4 or len(caption) > 200:
        return error_response("کپشن حداکثر ۴ کلمه و ۲۰۰ کاراکتر است", status_code=400)
    try:
        province_id = int(str(form.get("province_id") or ""))
        city_id = int(str(form.get("city_id") or ""))
        if not (0 < province_id <= 9223372036854775807 and 0 < city_id <= 9223372036854775807):
            raise ValueError
    except (ValueError, TypeError):
        return error_response("استان و شهر را از فهرست انتخاب کنید", status_code=400)
    city = await City.objects.select_related("province").filter(pk=city_id, province_id=province_id).afirst()
    if city is None:
        return error_response("شهر انتخاب‌شده متعلق به استان نیست", status_code=400)
    province = city.province

    try:
        saved_name = await sync_to_async(handle_save_file)(photo)
    except Exception:
        logger.exception("photo save failed")
        return error_response("خطا در ذخیره تصویر")

    try:
        gallery = await _create_gallery_db(
            user_id=user.id,
            photo_name=saved_name,
            caption=caption,
            province=province,
            city=city
        )
        return success_response("تصویر با موفقیت ثبت شد و در انتظار تایید است", gallery)
    except Exception:
        logger.exception("create_gallery failed")
        return error_response("خطا در ثبت تصویر")


@sync_to_async
def _create_gallery_db(user_id, photo_name, caption, province, city):
    g = Gallery.objects.create(
        user_id=user_id,
        photo=photo_name,
        caption=caption,
        province=province,
        city=city,
        status=Gallery.Status.PENDING  # به صورت پیش‌فرض در انتظار تایید
    )
    return _serialize_gallery(g, user_id, full=True)


# ═══════════════════════════════════════════════════════════
# ۲. حذف پست گالری
# ═══════════════════════════════════════════════════════════
@router.delete("/{gallery_id}/")
async def delete_gallery_endpoint(
    gallery_id: int,
    user: User = Depends(get_current_user),
):
    try:
        result = await _delete_gallery_db(gallery_id, user.id)
        if result.get("error"):
            return error_response(result["error"], status_code=400)
        return success_response("پست گالری با موفقیت حذف شد", {})
    except Exception:
        logger.exception("delete_gallery failed")
        return error_response("خطا در حذف تصویر")


@sync_to_async
def _delete_gallery_db(gallery_id, user_id):
    with transaction.atomic():
        g = Gallery.objects.select_for_update().filter(id=gallery_id).first()
        if not g:
            return {"error": "پست گالری یافت نشد"}
        if g.user_id != user_id:
            return {"error": "شما مجاز به حذف این پست نیستید"}

        # (اختیاری) حذف فیزیکی فایل از سرور
        # if g.photo:
        #     g.photo.delete(save=False)

        g.delete()
        return {"success": True}


# ═══════════════════════════════════════════════════════════
# ۳. لیست گالری (من، محبوب‌ترین، جدیدترین)
# ═══════════════════════════════════════════════════════════
@router.get("/list/")
async def list_galleries(
    filter_type: str = "newest", # گزینه‌ها: mine, newest, popular
    user: User = Depends(get_current_user),
):
    data = await _list_galleries_db(user.id, user.nature, filter_type)
    return success_response("لیست تصاویر", data)


@sync_to_async
def _list_galleries_db(user_id, user_nature, filter_type):
    qs = Gallery.objects.select_related("user", "province", "city").annotate(
        _likes_count=Count("likes", distinct=True),
        _liked_by_me=Exists(GalleryLike.objects.filter(gallery_id=OuterRef("pk"), user_id=user_id)),
    )

    if filter_type == "mine":
        # فقط پست‌های خود کاربر (چه تایید شده چه در انتظار)
        qs = qs.filter(user_id=user_id)
    else:
        # برای دیگران، فقط پست‌های تایید شده نمایش داده می‌شوند
        qs = qs.filter(status=Gallery.Status.APPROVED, user_nature=user_nature)

    # اعمال فیلترها
    if filter_type == "popular":
        # مرتب‌سازی بر اساس بیشترین لایک
        qs = qs.order_by('-_likes_count', '-created_at')
    else:
        # پیش‌فرض (newest): مرتب‌سازی بر اساس جدیدترین
        qs = qs.order_by('-created_at')

    return [_serialize_gallery(g, user_id, full=True) for g in qs]


# ═══════════════════════════════════════════════════════════
# ۴. لایک و دیسلایک (Toggle)
# ═══════════════════════════════════════════════════════════
@router.post("/{gallery_id}/like/")
async def toggle_like_endpoint(
    gallery_id: int,
    user: User = Depends(get_current_user),
):
    try:
        result = await _toggle_like_db(gallery_id, user.id)
        if result.get("error"):
            return error_response(result["error"], status_code=400)
        
        msg = "لایک شد" if result["is_liked"] else "لایک برداشته شد"
        return success_response(msg, result)
    except Exception:
        logger.exception("toggle_like failed")
        return error_response("خطا در ثبت لایک")


@sync_to_async
def _toggle_like_db(gallery_id, user_id):
    with transaction.atomic():
        g = Gallery.objects.select_for_update().filter(id=gallery_id).first()
        if not g:
            return {"error": "پست گالری یافت نشد"}
        
        if g.status != Gallery.Status.APPROVED:
            return {"error": "امکان لایک این پست وجود ندارد"}

        viewer_nature = User.objects.filter(pk=user_id).values_list("nature", flat=True).first()
        if g.user_nature != viewer_nature:
            return {"error": "امکان لایک این پست وجود ندارد"}
        if g.user_id == user_id:
            return {"error": "شما نمی‌توانید پست خودتان را لایک کنید"}

        # بررسی وجود لایک
        like = GalleryLike.objects.filter(gallery_id=gallery_id, user_id=user_id).first()
        
        if like:
            # اگر لایک کرده بود، دیسلایک (حذف) می‌شود
            like.delete()
            is_liked = False
        else:
            # اگر لایک نکرده بود، لایک می‌شود
            GalleryLike.objects.create(gallery_id=gallery_id, user_id=user_id)
            is_liked = True

        return {
            "is_liked": is_liked,
            "likes_count": GalleryLike.objects.filter(gallery_id=gallery_id).count()
        }


# ═══════════════════════════════════════════════════════════
# ۵. جزئیات یک تصویر
# ═══════════════════════════════════════════════════════════
@router.get("/{gallery_id}/")
async def get_gallery_detail(
    gallery_id: int,
    user: User = Depends(get_current_user),
):
    data = await _get_gallery_db(gallery_id, user.id, user.nature)
    if not data:
        return error_response("تصویر یافت نشد یا دسترسی ندارید", status_code=404)
    return success_response("جزئیات تصویر", data)

@sync_to_async
def _get_gallery_db(gallery_id, user_id, user_nature):
    g = Gallery.objects.select_related("user", "province", "city").filter(id=gallery_id).first()
    if not g:
        return None
    
    # اگر عکس تایید نشده باشد، فقط صاحبش می‌تواند ببیند
    if g.user_id != user_id and (g.status != Gallery.Status.APPROVED or g.user_nature != user_nature):
        return None
        
    return _serialize_gallery(g, user_id, full=True)