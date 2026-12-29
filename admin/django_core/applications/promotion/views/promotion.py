# Path: applications/promotion/views/promotion.py

# applications/promotion/views/promotion.py

import logging

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg

from ..clean_data import promotion__clean__data, promotion_item__clean__data
from django.db import transaction
from django.db.models.deletion import ProtectedError
from applications.core.review_panel import validate_upload
from ..models import Promotion, PromotionItem, PromotionOrder
from ..repositories import (
    promotion__store,
    promotion_item__delete,
    promotion_item__store,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# Filter helper — بین لیست و اکسل مشترک
# ═══════════════════════════════════════════════════════════
def _filtered_promotions_qs(request):
    qs = Promotion.objects.all()

    q = (request.GET.get("q") or "").strip()
    if q:
        condition = Q(title__icontains=q) | Q(audience__icontains=q)
        if q.isdecimal() and len(q) <= 10:
            condition |= Q(stock=int(q))
        qs = qs.filter(condition)

    sort = request.GET.get("sort", "desc")
    if sort == "asc":
        qs = qs.order_by("id")
    elif sort == "active":
        qs = qs.filter(is_active=True).order_by("-id")
    elif sort == "deactive":
        qs = qs.filter(is_active=False).order_by("-id")
    else:
        qs = qs.order_by("-id")

    return qs, q, sort


# ═══════════════════════════════════════════════════════════
# PROMOTION LIST
# ═══════════════════════════════════════════════════════════
@is_admin_required
def promotion_index(request):
    RequiredAccess(request, "PromotionRead")

    qs, q, sort = _filtered_promotions_qs(request)

    try:
        count = int(request.GET.get("count", "10"))
    except ValueError:
        count = 10

    paginator = Paginator(qs, max(1, min(count, 100)))
    page = paginator.get_page(request.GET.get("page"))

    data = {
        "pageTitle": "اقلام تبلیغاتی",
        "newUrl": reverse("app_promotion:promotion_create"),
        "searchUrl": reverse("app_promotion:promotion_index"),
        "exportUrl": reverse("app_promotion:promotion_export"),   # ← جدید
        "searchText": q,
        "searchSort": sort,
        "searchCount": count,
        "sortWithActiveDeactive": 1,
        "all": page,
        "total": paginator.count,
    }
    return render(request, "pages/promotion/all_promotions.html", {"data": data, "page": page})


# ═══════════════════════════════════════════════════════════
# PROMOTION EXPORT — خروجی اکسل با فیلترهای فعلی
# ═══════════════════════════════════════════════════════════
@is_admin_required
def promotion_export(request):
    RequiredAccess(request, "PromotionRead")

    qs, _q, _sort = _filtered_promotions_qs(request)

    # برای شمارش آیتم‌ها بدون N+1
    qs = qs.annotate(
        _items_count=Count("promotion_items_relation", distinct=True),
        _active_items_count=Count(
            "promotion_items_relation",
            filter=Q(promotion_items_relation__is_active=True),
            distinct=True,
        ),
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "پک‌های تبلیغاتی"
    ws.sheet_view.rightToLeft = True

    headers = [
        "#",
        "نام قلم", "مخاطب", "موجودی",
        "تعداد آیتم",
        "آیتم‌های فعال",
        "وضعیت",
        "تاریخ ایجاد",
    ]
    ws.append(headers)

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="4472C4")
    for cell in ws[1]:
        cell.font = head_font
        cell.fill = head_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for p in qs.iterator():
        ws.append([
            p.id,
            p.title, p.audience, p.stock,
            p._items_count,
            p._active_items_count,
            "فعال" if p.is_active else "غیرفعال",
            p.created_at.strftime("%Y-%m-%d %H:%M") if p.created_at else "",
        ])

    for col_cells in ws.columns:
        for cell in col_cells:
            if cell.data_type == "f":
                cell.data_type = "s"
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = min(max(length + 2, 10), 60)

    filename = f"promotions_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(resp)
    return resp


# ═══════════════════════════════════════════════════════════
# PROMOTION CREATE  (بدون تغییر)
# ═══════════════════════════════════════════════════════════
@is_admin_required
def promotion_create(request):
    RequiredAccess(request, "PromotionCreate")
    return _editor(request)


@is_admin_required
def promotion_update(request, id):
    RequiredAccess(request, "PromotionUpdate")
    return _editor(request, instance=get_object_or_404(Promotion, pk=id))


@is_admin_required
def promotion_item_create(request, id):
    RequiredAccess(request, "PromotionUpdate")
    return _editor(request, parent=get_object_or_404(Promotion, pk=id))


@is_admin_required
def promotion_item_update(request, id, item_id):
    RequiredAccess(request, "PromotionUpdate")
    parent = get_object_or_404(Promotion, pk=id)
    return _editor(request, parent, get_object_or_404(PromotionItem, pk=item_id, promotion=parent))


def _editor(request, parent=None, instance=None):
    errors = []
    values = instance or {"is_active": True, "audience": "همه اعضا"}
    if request.method == "POST":
        values = request.POST
        clean = promotion_item__clean__data if parent else promotion__clean__data
        cleaned, errors = clean(values)
        if not errors:
            try:
                if parent and "photo" in request.FILES:
                    validate_upload(request.FILES["photo"], limit=5)
                with transaction.atomic():
                    if instance:
                        current = get_object_or_404(type(instance).objects.select_for_update(), pk=instance.pk)
                        if current.updated_at.isoformat() != values.get("version"):
                            response_msg(request, messages.ERROR, "اطلاعات تغییر کرده است. مقادیر تازه را بررسی کنید.")
                            return redirect(request.path)
                        instance = current
                    if parent:
                        promotion_item__store(request, parent, cleaned, item=instance)
                    else:
                        promotion__store(cleaned, item=instance)
            except ValueError as exc:
                errors.append(str(exc))
            except ProtectedError:
                errors.append("امکان تغییر این مورد وجود ندارد.")
            else:
                response_msg(request, messages.SUCCESS, "تغییرات ذخیره شد.")
                if parent:
                    return redirect("app_promotion:promotion_detail", id=parent.pk)
                return redirect("app_promotion:promotion_index")
    return render(request, "pages/promotion/editor.html", {
        "parent": parent, "instance": instance, "values": values, "errors": errors,
    })


@is_admin_required
def promotion_delete(request, id):
    RequiredAccess(request, "PromotionDelete")
    if request.method != "POST":
        response_msg(request, messages.ERROR, "درخواست نامعتبر")
        return redirect("app_promotion:promotion_index")

    promotion = get_object_or_404(Promotion, id=id)

    if promotion.promotion_items_relation.exists():
        response_msg(request, messages.ERROR, "این پک دارای آیتم است. ابتدا آیتم‌ها را حذف کنید.")
        return redirect("app_promotion:promotion_index")

    if promotion.promotion_orders_relation.exists():
        response_msg(request, messages.ERROR, "این پک دارای سفارش است و قابل حذف نیست.")
        return redirect("app_promotion:promotion_index")

    try:
        promotion.delete()
    except ProtectedError:
        response_msg(request, messages.ERROR, "این پک دارای آیتم یا سفارش است.")
        return redirect("app_promotion:promotion_index")
    response_msg(request, messages.SUCCESS, "پک تبلیغاتی حذف شد")
    return redirect("app_promotion:promotion_index")


# ═══════════════════════════════════════════════════════════
# PROMOTION DETAIL  (بدون تغییر)
# ═══════════════════════════════════════════════════════════
@is_admin_required
def promotion_detail(request, id):
    RequiredAccess(request, "PromotionRead")
    promotion = get_object_or_404(Promotion, id=id)
    items = promotion.promotion_items_relation.order_by("-created_at")
    return render(request, "pages/promotion/promotion_detail.html", {
        "promotion": promotion,
        "items": items,
    })


# ═══════════════════════════════════════════════════════════
# PROMOTION ITEM — Create  (بدون تغییر)
# ═══════════════════════════════════════════════════════════
@is_admin_required
def promotion_item_delete(request, id, item_id):
    RequiredAccess(request, "PromotionUpdate")
    if request.method != "POST":
        response_msg(request, messages.ERROR, "درخواست نامعتبر")
        return redirect("app_promotion:promotion_detail", id=id)

    promotion = get_object_or_404(Promotion, id=id)
    item = get_object_or_404(PromotionItem, id=item_id, promotion=promotion)

    promotion_item__delete(item)
    response_msg(request, messages.SUCCESS, "آیتم حذف شد")
    return redirect("app_promotion:promotion_detail", id=id)