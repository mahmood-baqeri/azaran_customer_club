# Path: applications/visit/views/visit.py

# applications/visit/views/visit.py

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

from ..panel import VisitForm
from ..repositories import seats
from applications.user.member_panel import digits, parse_date, jalali
from applications.core.processors import adminAccess
from django.views.decorators.http import require_http_methods, require_GET
from ..forms import visit__filters, visit__form
from ..models import RequestVisit, Visit
from ..repositories import (
    visit__delete,
    visit__stats,
    visit__store,
    visit__toggle_active,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# Filter helper
# ═══════════════════════════════════════════════════════════
def _filtered_visits_qs(request):
    qs = Visit.objects.annotate(people=seats("requests__"),
        approved_count=Count(
            "requests",
            filter=Q(requests__status=RequestVisit.Status.APPROVED),
            distinct=True,
        ),
        pending_count=Count(
            "requests",
            filter=Q(requests__status=RequestVisit.Status.PENDING),
            distinct=True,
        ),
    )

    q = (request.GET.get("q") or "").strip()
    if q:
        q = digits(q[:200])
        match = Q(title__icontains=q)
        if q.isdecimal() and len(q) <= 18:
            match |= Q(id=int(q))
            if len(q) < 10:
                match |= Q(capacity=int(q))
        try:
            match |= Q(date__date=parse_date(q))
        except (ValueError,TypeError,OverflowError):
            pass
        qs = qs.filter(match)

    is_active = (request.GET.get("is_active") or "").strip()
    if is_active == "1":
        qs = qs.filter(is_active=True)
    elif is_active == "0":
        qs = qs.filter(is_active=False)

    date_from = request.GET.get("date_from")
    if date_from:
        try:
            qs = qs.filter(date__date__gte=parse_date(date_from))
        except (ValueError,TypeError,OverflowError):
            return qs.none()

    sort = request.GET.get("sort", "date_desc")
    if sort == "date_asc":
        qs = qs.order_by("date")
    elif sort == "created_desc":
        qs = qs.order_by("-created_at")
    elif sort == "created_asc":
        qs = qs.order_by("created_at")
    else:
        qs = qs.order_by("-date")

    return qs


# ═══════════════════════════════════════════════════════════
# LIST
# ═══════════════════════════════════════════════════════════
@is_admin_required
def visit_index(request):
    RequiredAccess(request, "VisitRead")
    qs = _filtered_visits_qs(request)

    try:
        count = int(request.GET.get("count", "20"))
    except ValueError:
        count = 20

    paginator = Paginator(qs, max(1,min(100,count)))
    page = paginator.get_page(request.GET.get("page"))

    for v in page:
        v.remaining = (
            max(0, v.capacity - v.people) if v.capacity is not None else None
        )
        
    data = {"all":page}
    return render(request, "pages/visit/all_visits.html", {"data": data})


# ═══════════════════════════════════════════════════════════
# EXPORT
# ═══════════════════════════════════════════════════════════
@is_admin_required
def visit_export(request):
    RequiredAccess(request, "VisitRead")
    qs = _filtered_visits_qs(request)

    wb = Workbook()
    ws = wb.active
    ws.title = "بازدیدها"
    ws.sheet_view.rightToLeft = True

    headers = [
        "#", "عنوان", "تاریخ بازدید", "ظرفیت", "تأیید‌شده", "در انتظار",
        "باقی‌مانده", "وضعیت", "تاریخ ایجاد",
    ]
    ws.append(headers)

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="4472C4")
    for c in ws[1]:
        c.font = head_font
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")

    for v in qs.iterator():
        remaining = ""
        if v.capacity:
            remaining = max(0, v.capacity - v.people)

        ws.append([
            v.id, v.title,
            jalali(v.date) + timezone.localtime(v.date).strftime(" %H:%M") if v.date else "",
            v.capacity or "نامحدود",
            v.approved_count,
            v.pending_count,
            remaining,
            "فعال" if v.is_active else "غیرفعال",
            v.created_at.strftime("%Y-%m-%d %H:%M") if v.created_at else "",
        ])

        for cell in ws[ws.max_row]:
            if cell.data_type == "f":
                cell.data_type = "s"
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = min(max(length + 2, 10), 60)

    filename = f"visits_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(resp)
    return resp


# ═══════════════════════════════════════════════════════════
# CREATE
# ═══════════════════════════════════════════════════════════
def _editor(request,item=None,readonly=False):
    form = VisitForm(request.POST if request.method=="POST" else None,item=item)
    if form.is_valid():
        try:
            visit__store(form.cleaned_data,item)
        except ValueError as exc:
            form.add_error("capacity",str(exc))
        else:
            response_msg(request,messages.SUCCESS,"برنامه بازدید ذخیره شد.")
            return redirect("app_visit:visit_index")
    return render(request,"pages/visit/visit_detail.html",dict(
        item=item,form=form,readonly=readonly,stats=visit__stats(item) if item else None))


@is_admin_required
@require_http_methods(["GET","POST"])
def visit_create(request):
    RequiredAccess(request,"VisitCreate")
    return _editor(request)


@is_admin_required
@require_http_methods(["GET","POST"])
def visit_update(request,id):
    RequiredAccess(request,"VisitUpdate")
    return _editor(request,get_object_or_404(Visit,pk=id))


@is_admin_required
@require_GET
def visit_detail(request,id):
    RequiredAccess(request,"VisitRead")
    return _editor(request,get_object_or_404(Visit,pk=id),
                   readonly="VisitUpdate" not in adminAccess(request)["adminAccess"])


@is_admin_required
def visit_delete(request, id):
    RequiredAccess(request, "VisitDelete")
    if request.method != "POST":
        return redirect("app_visit:visit_index")

    try:
        visit__delete(id)
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_visit:visit_detail", id=id)
    except Exception:
        logger.exception("visit_delete failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در حذف")
        return redirect("app_visit:visit_detail", id=id)

    response_msg(request, messages.SUCCESS, "بازدید حذف شد")
    return redirect("app_visit:visit_index")


# ═══════════════════════════════════════════════════════════
# TOGGLE ACTIVE
# ═══════════════════════════════════════════════════════════
@is_admin_required
def visit_toggle_active(request, id):
    RequiredAccess(request, "VisitUpdate")
    if request.method != "POST":
        return redirect("app_visit:visit_detail", id=id)

    try:
        is_active = visit__toggle_active(id)
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_visit:visit_detail", id=id)

    response_msg(
        request, messages.SUCCESS,
        "بازدید فعال شد" if is_active else "بازدید غیرفعال شد",
    )
    return redirect("app_visit:visit_detail", id=id)