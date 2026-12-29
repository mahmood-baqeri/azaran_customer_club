# Path: applications/gallery/views/gallery_view.py

# applications/gallery/views/gallery_view.py

import logging

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from applications.user.member_panel import digits, jalali
from applications.user.models import User
from applications.setting.models import Province, City
from applications.score.api import get_balance
from applications.core.review_panel import validate_upload
from django.utils import timezone

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg

from ..clean_data import gallery__clean__data
from ..panel import filtered, listing
from ..review import decide, reward
from ..models import Gallery, GalleryLike
from ..repositories import (
    gallery__delete,
    gallery__store,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════

@is_admin_required
def gallery_index(request):
    RequiredAccess(request, "GalleryRead")
    return render(request, "pages/gallery/all_galleries.html", listing(request.GET))


@is_admin_required
def gallery_export(request):
    RequiredAccess(request, "GalleryRead")
    try:
        qs, _, _ = filtered(request.GET, export=True)
    except ValueError as exc:
        response_msg(request, messages.ERROR, str(exc))
        return redirect("app_gallery:gallery_index")
    if not qs.exists():
        response_msg(request, messages.ERROR, "ردیفی برای دریافت وجود ندارد.")
        return redirect("app_gallery:gallery_index")

    wb = Workbook()
    ws = wb.active
    ws.title = "گالری"
    ws.sheet_view.rightToLeft = True

    headers = [
        "#", "کاربر", "موبایل", "کپشن", "لوکیشن",
        "پسند", "وضعیت", "تاریخ ارسال", "گروه", "امتیاز",
    ]
    ws.append(headers)

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="4472C4")
    for c in ws[1]:
        c.font = head_font
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")

    for g in qs.iterator():
        ws.append([
            g.id,
            g.user.full_name if g.user else "",
            g.user.mobile if g.user else "",
            g.caption or "",
            g.location_display or "",
            g.like_count,
            g.get_status_display(),
            jalali(g.created_at), g.get_user_nature_display(), g.points or 0,
        ])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if cell.data_type == "f":
                cell.data_type = "s"
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = min(max(length + 2, 10), 60)

    filename = f"gallery_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(resp)
    return resp


# ═══════════════════════════════════════════════════════════
# CREATE
# ═══════════════════════════════════════════════════════════

@is_admin_required
def gallery_create(request):
    RequiredAccess(request, "GalleryCreate")
    return _editor(request)


@is_admin_required
def gallery_update(request, id):
    RequiredAccess(request, "GalleryUpdate")
    return _editor(request, get_object_or_404(Gallery.objects.select_related("user"), pk=id))


def _editor(request, item=None):
    values = request.POST.copy()
    errors = []
    if request.method == "GET" and "province" in request.GET:
        key = request.GET["province"]
        cities = City.objects.filter(province_id=int(key)).order_by("name") if key.isdecimal() and len(key) < 19 else City.objects.none()
        return JsonResponse({"cities": list(cities.values("id", "name"))})
    if request.method == "POST":
        if not item:
            mobile = digits(values.get("mobile", "").strip())
            owner = User.objects.filter(mobile=mobile, deleted_at__isnull=True, is_active=True,
                                        is_staff=False, is_superuser=False, nature__in=["seller","executive"]).first() if mobile else None
            values["user"] = str(owner.pk) if owner else ""
        for key in ("province", "city"):
            if len(values.get(key, "")) > 18 or not values.get(key, "").isdecimal():
                values[key] = ""
        clean, errors = gallery__clean__data(values, request.FILES, current_gallery=item)
        if not errors:
            try:
                if clean["photo"]:
                    validate_upload(clean["photo"], limit=5)
                with transaction.atomic():
                    if item:
                        item = get_object_or_404(Gallery.objects.select_for_update(), pk=item.pk)
                        if item.status == "approved":
                            raise ValueError("برای ویرایش ابتدا عکس را از انتشار خارج کنید.")
                    saved = gallery__store(clean, item=item)
            except ValueError as exc:
                errors.append(str(exc))
            else:
                response_msg(request, messages.SUCCESS, "عکس ذخیره شد.")
                return redirect("app_gallery:gallery_detail", id=saved.pk)
    province = values.get("province", str(item.province_id) if item and item.province_id else "")
    return render(request, "pages/gallery/editor.html", dict(
        item=item, errors=errors, province=province, provinces=Province.objects.order_by("name"),
        cities=City.objects.filter(province_id=province).order_by("name") if province else (),
        city=values.get("city", str(item.city_id) if item else ""),
        caption=values.get("caption", item.caption if item else ""), mobile=values.get("mobile", ""),
    ))


@is_admin_required
def gallery_detail(request, id):
    RequiredAccess(request, "GalleryRead")
    item = get_object_or_404(Gallery.objects.select_related("user","province","city").annotate(
        like_count=Count("likes")), pk=id)
    history = list(item.reviews.select_related("reviewer")[:30])
    likes = GalleryLike.objects.filter(gallery=item).select_related("user").order_by("-created_at", "-pk")
    return render(request, "pages/gallery/gallery_detail.html", dict(
        item=item, history=history, latest=history[0] if history else None, reward=reward(),
        balance=get_balance(item.user)["current_balance"], likes=Paginator(likes, 20).get_page(request.GET.get("page")),
    ))


@is_admin_required
def gallery_delete(request, id):
    RequiredAccess(request, "GalleryDelete")
    if request.method != "POST":
        return redirect("app_gallery:gallery_index")

    try:
        gallery__delete(id)
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_gallery:gallery_detail", id=id)
    except Exception:
        logger.exception("gallery_delete failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در حذف")
        return redirect("app_gallery:gallery_detail", id=id)

    response_msg(request, messages.SUCCESS, "پست حذف شد")
    return redirect("app_gallery:gallery_index")


# ═══════════════════════════════════════════════════════════
# APPROVE
# ═══════════════════════════════════════════════════════════

@is_admin_required
def gallery_approve(request, id):
    RequiredAccess(request, "GalleryUpdate")
    return _decision(request, id, Gallery.Status.APPROVED)


@is_admin_required
def gallery_reject(request, id):
    RequiredAccess(request, "GalleryUpdate")
    return _decision(request, id, Gallery.Status.REJECTED)


@is_admin_required
def gallery_pending(request, id):
    RequiredAccess(request, "GalleryUpdate")
    return _decision(request, id, Gallery.Status.PENDING)


def _decision(request, id, status):
    if request.method == "POST":
        try:
            if request.POST.get("verdict", status) != status:
                raise ValueError("وضعیت انتخابی با درخواست تطابق ندارد.")
            decide(id, request.user, status, request.POST.get("reason", ""), request.POST.get("version", "0"),
                   request.POST.get("updated"))
        except ValueError as exc:
            response_msg(request, messages.ERROR, str(exc))
        except Gallery.DoesNotExist:
            return redirect("app_gallery:gallery_index")
        else:
            response_msg(request, messages.SUCCESS, "تصمیم ثبت شد.")
    return redirect("app_gallery:gallery_detail", id=id)
