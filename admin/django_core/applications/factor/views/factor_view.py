# Path: applications/factor/views/factor_view.py

# applications/factor/views/factor_view.py

import logging

from django.contrib import messages
from applications.core import review_panel
from applications.score.models import UserScore
from ..panel import save_factor
from applications.user.member_panel import jalali
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg

from ..clean_data import reject__clean__data
from ..models import Factor
from ..repositories import (
    factor__approve,
    factor__delete,
    factor__reject,
)
from ..services import FactorError

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# Filter helper
# ═══════════════════════════════════════════════════════════
def _filtered_factors_qs(request, *, include_status=True):
    rows = Factor.objects.all().select_related("user", "approved_by")
    return review_panel.filtered(rows, request.GET, False, include_status=include_status)


@is_admin_required
def factor_index(request):
    RequiredAccess(request, "FactorRead")
    qs = _filtered_factors_qs(request, include_status=False)
    context = review_panel.listing(request, qs, False)
    return render(request, "pages/factor/all_factors.html", context)


@is_admin_required
def factor_export(request):
    RequiredAccess(request, "FactorRead")
    qs = review_panel.scored(_filtered_factors_qs(request), False)

    wb = Workbook()
    ws = wb.active
    ws.title = "فاکتورها"
    ws.sheet_view.rightToLeft = True

    headers = [
        "#", "شماره فاکتور", "کاربر", "موبایل", "مبلغ (ریال)",
        "تاریخ صدور", "فروشگاه", "تلفن فروشنده", "وضعیت",
        "تأییدکننده", "تاریخ ایجاد", "دلیل رد",
    ]
    ws.append([*headers, "امتیاز"])

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="4472C4")
    for c in ws[1]:
        c.font = head_font
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")

    for f in qs.iterator():
        ws.append([
            f.id,
            f.invoice_number or "",
            f.user.full_name if f.user else "",
            f.user.mobile if f.user else "",
            f.amount or 0,
            f.invoice_issue_at.strftime("%Y-%m-%d") if f.invoice_issue_at else "",
            f.shop_name or "",
            f.seller_phone or "",
            f.get_status_display(),
            f.approved_by.full_name if f.approved_by else "",
            f.created_at.strftime("%Y-%m-%d %H:%M") if f.created_at else "",
            f.rejection_reason or "",
        ] + [f.points])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if cell.data_type == "f":
                cell.data_type = "s"
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = min(max(length + 2, 10), 60)

    filename = f"factors_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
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
def factor_create(request):
    RequiredAccess(request, "FactorCreate")
    if request.method == "GET" and "member" in request.GET:
        return review_panel.owner_results(request, False)
    return _editor(request)


@is_admin_required
def factor_update(request, id):
    RequiredAccess(request, "FactorUpdate")
    item = get_object_or_404(Factor.objects.all().select_related("user"), pk=id)
    if item.status != "pending":
        response_msg(request, messages.ERROR, "فقط موارد در انتظار قابل ویرایش هستند.")
        return redirect("app_factor:factor_detail", id=id)
    return _editor(request, item)


def _editor(request, item=None):
    error = ""
    if request.method == "POST":
        try:
            saved = save_factor(request, item)
        except (FactorError, ValueError) as exc:
            error = str(exc)
        except Exception:
            logger.exception("Saving factor failed")
            error = "ذخیره انجام نشد. اطلاعات و فایل‌ها را بررسی کنید."
        else:
            response_msg(request, messages.SUCCESS, "فاکتور ذخیره شد.")
            return redirect("app_factor:factor_detail", id=saved.pk)
    context = dict(
        is_project=False, item=item, values=request.POST if request.method == "POST" else item,
        error=error, owner=review_panel.selected_owner(request.POST, False) if not item else None,
        date_value=request.POST.get("invoice_issue_at", jalali(item.invoice_issue_at) if item else ""),
    )

    return render(request, "pages/review_panel/editor.html", context)


@is_admin_required
def factor_detail(request, id):
    RequiredAccess(request, "FactorRead")
    rows = Factor.objects.all().select_related("user", "approved_by")
    item = get_object_or_404(review_panel.scored(rows, False), pk=id)
    balance = UserScore.objects.filter(user_id=item.user_id).values_list("current_balance", flat=True).first() or 0
    context = dict(item=item, balance=balance, is_project=False)

    return render(request, "pages/factor/factor_detail.html", context)


@is_admin_required
def factor_delete(request, id):
    RequiredAccess(request, "FactorDelete")
    if request.method != "POST":
        return redirect("app_factor:factor_index")

    try:
        factor__delete(id)
    except FactorError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_factor:factor_detail", id=id)
    except Exception:
        logger.exception("factor_delete failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در حذف")
        return redirect("app_factor:factor_detail", id=id)

    response_msg(request, messages.SUCCESS, "فاکتور حذف شد")
    return redirect("app_factor:factor_index")


# ═══════════════════════════════════════════════════════════
# APPROVE
# ═══════════════════════════════════════════════════════════
@is_admin_required
def factor_approve_action(request, id):
    RequiredAccess(request, "FactorUpdate")
    if request.method != "POST":
        return redirect("app_factor:factor_detail", id=id)

    try:
        factor__approve(id, admin=request.user, manual_points=review_panel.manual_score(request.POST),
                         note=request.POST.get("reason", "").strip()[:2000])
    except (FactorError, ValueError) as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_factor:factor_detail", id=id)
    except Exception:
        logger.exception("factor_approve failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در تأیید فاکتور")
        return redirect("app_factor:factor_detail", id=id)

    response_msg(request, messages.SUCCESS, "فاکتور تأیید شد و امتیاز اعطا شد")
    return redirect("app_factor:factor_detail", id=id)


# ═══════════════════════════════════════════════════════════
# REJECT
# ═══════════════════════════════════════════════════════════
@is_admin_required
def factor_reject_action(request, id):
    RequiredAccess(request, "FactorUpdate")
    if request.method != "POST":
        return redirect("app_factor:factor_detail", id=id)

    cleaned, errors = reject__clean__data(request.POST)
    if errors:
        for e in errors:
            response_msg(request, messages.ERROR, e)
        return redirect("app_factor:factor_detail", id=id)

    try:
        factor__reject(id, admin=request.user, reason=cleaned["reason"])
    except FactorError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_factor:factor_detail", id=id)
    except Exception:
        logger.exception("factor_reject failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در رد فاکتور")
        return redirect("app_factor:factor_detail", id=id)

    response_msg(request, messages.SUCCESS, "فاکتور رد شد")
    return redirect("app_factor:factor_detail", id=id)