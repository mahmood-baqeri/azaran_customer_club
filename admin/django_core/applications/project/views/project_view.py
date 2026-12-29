# Path: applications/project/views/project_view.py

# applications/project/views/project_view.py

import logging

from django.contrib import messages
from applications.core import review_panel
from applications.score.models import UserScore
from ..panel import save_project, photo_fields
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

from ..clean_data import attachment__clean__data, colleague__clean__data, reject__clean__data
from ..forms import attachment__form, colleague__form
from ..models import Project
from ..repositories import (
    project__add_colleague,
    project__approve,
    project__delete,
    project__reject,
    project__remove_attachment,
    project__remove_colleague,
    project__upload_attachment,
)
from ..services import ProjectError

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# Filter helper
# ═══════════════════════════════════════════════════════════
def _filtered_projects_qs(request, *, include_status=True):
    rows = Project.objects.exclude(status="draft").select_related("user", "approved_by")
    return review_panel.filtered(rows, request.GET, True, include_status=include_status)


@is_admin_required
def project_index(request):
    RequiredAccess(request, "ProjectRead")
    qs = _filtered_projects_qs(request, include_status=False)
    context = review_panel.listing(request, qs, True)
    return render(request, "pages/project/all_projects.html", context)


@is_admin_required
def project_export(request):
    RequiredAccess(request, "ProjectRead")
    qs = review_panel.scored(_filtered_projects_qs(request), True)

    wb = Workbook()
    ws = wb.active
    ws.title = "پروژه‌ها"
    ws.sheet_view.rightToLeft = True

    headers = [
        "#", "نوع", "عنوان", "صاحب پروژه", "موبایل",
        "آدرس", "وضعیت", "تعداد واحد", "شیرآبی", "شیرگازی",
        "اتصالات", "متراژ لوله", "تأییدکننده",
        "تاریخ ایجاد", "تاریخ اتمام",
    ]
    ws.append([*headers, "امتیاز"])

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="4472C4")
    for c in ws[1]:
        c.font = head_font
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")

    for p in qs.iterator():
        ws.append([
            p.id, p.get_type_display(), p.title or "",
            p.user.full_name if p.user else "",
            p.user.mobile if p.user else "",
            p.address or "",
            p.get_status_display(),
            p.unit_count or 0, p.number_water_taps or 0,
            p.number_gas_taps or 0, p.number_connections or 0,
            p.pipe_length or 0,
            p.approved_by.full_name if p.approved_by else "",
            p.created_at.strftime("%Y-%m-%d %H:%M") if p.created_at else "",
            p.completion_at.strftime("%Y-%m-%d") if p.completion_at else "",
        ] + [p.points])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if cell.data_type == "f":
                cell.data_type = "s"
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = min(max(length + 2, 10), 60)

    filename = f"projects_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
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
def project_create(request):
    RequiredAccess(request, "ProjectCreate")
    if request.method == "GET" and "member" in request.GET:
        return review_panel.owner_results(request, True)
    return _editor(request)


@is_admin_required
def project_update(request, id):
    RequiredAccess(request, "ProjectUpdate")
    item = get_object_or_404(Project.objects.exclude(status="draft").select_related("user"), pk=id)
    if item.status != "pending":
        response_msg(request, messages.ERROR, "فقط موارد در انتظار قابل ویرایش هستند.")
        return redirect("project:project_detail", id=id)
    return _editor(request, item)


def _editor(request, item=None):
    error = ""
    if request.method == "POST":
        try:
            saved = save_project(request, item)
        except (ProjectError, ValueError) as exc:
            error = str(exc)
        except Exception:
            logger.exception("Saving project failed")
            error = "ذخیره انجام نشد. اطلاعات و فایل‌ها را بررسی کنید."
        else:
            response_msg(request, messages.SUCCESS, "پروژه ذخیره شد.")
            return redirect("project:project_detail", id=saved.pk)
    context = dict(
        is_project=True, item=item, values=request.POST if request.method == "POST" else item,
        error=error, owner=review_panel.selected_owner(request.POST, True) if not item else None,
        date_value=request.POST.get("completion_at", jalali(item.completion_at) if item else ""),
    )
    context["photos"] = photo_fields(item)
    return render(request, "pages/review_panel/editor.html", context)


@is_admin_required
def project_detail(request, id):
    RequiredAccess(request, "ProjectRead")
    rows = Project.objects.exclude(status="draft").select_related("user", "approved_by")
    item = get_object_or_404(review_panel.scored(rows, True), pk=id)
    balance = UserScore.objects.filter(user_id=item.user_id).values_list("current_balance", flat=True).first() or 0
    context = dict(item=item, balance=balance, is_project=True)
    context["colleagues"] = item.colleagues.select_related("user")
    context["attachments"] = item.attachments.all()
    return render(request, "pages/project/project_detail.html", context)


@is_admin_required
def project_delete(request, id):
    RequiredAccess(request, "ProjectDelete")
    if request.method != "POST":
        return redirect("project:project_index")

    try:
        project__delete(id, user=request.user, as_admin=True)
    except ProjectError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("project:project_detail", id=id)
    except Exception:
        logger.exception("project_delete failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در حذف")
        return redirect("project:project_detail", id=id)

    response_msg(request, messages.SUCCESS, "پروژه حذف شد")
    return redirect("project:project_index")


# ═══════════════════════════════════════════════════════════
# APPROVE / REJECT
# ═══════════════════════════════════════════════════════════
@is_admin_required
def project_approve_action(request, id):
    RequiredAccess(request, "ProjectUpdate")
    if request.method != "POST":
        return redirect("project:project_detail", id=id)

    try:
        project__approve(id, admin=request.user, manual_points=review_panel.manual_score(request.POST),
                         note=request.POST.get("reason", "").strip()[:2000])
    except (ProjectError, ValueError) as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("project:project_detail", id=id)
    except Exception:
        logger.exception("project_approve failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در تأیید")
        return redirect("project:project_detail", id=id)

    response_msg(request, messages.SUCCESS, "پروژه تأیید شد و امتیازها اعطا شدند")
    return redirect("project:project_detail", id=id)


@is_admin_required
def project_reject_action(request, id):
    RequiredAccess(request, "ProjectUpdate")
    if request.method != "POST":
        return redirect("project:project_detail", id=id)

    cleaned, errors = reject__clean__data(request.POST)
    if errors:
        for e in errors:
            response_msg(request, messages.ERROR, e)
        return redirect("project:project_detail", id=id)

    try:
        project__reject(id, admin=request.user, reason=cleaned["reason"])
    except ProjectError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("project:project_detail", id=id)
    except Exception:
        logger.exception("project_reject failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در رد")
        return redirect("project:project_detail", id=id)

    response_msg(request, messages.SUCCESS, "پروژه رد شد")
    return redirect("project:project_detail", id=id)


# ═══════════════════════════════════════════════════════════
# COLLEAGUE — Add / Delete
# ═══════════════════════════════════════════════════════════
@is_admin_required
def project_colleague_add(request, id):
    RequiredAccess(request, "ProjectUpdate")
    project = get_object_or_404(Project, id=id, status="pending")

    if request.method == "POST":
        cleaned, errors = colleague__clean__data(request.POST)
        if errors:
            for e in errors:
                response_msg(request, messages.ERROR, e)
            return render(request, "pages/review_panel/extra.html", {
                "data": {
                    "pageTitle": f"افزودن همکار به «{project}»",
                    "backUrl": reverse("project:project_detail", kwargs={"id": project.id}),
                    "storeUrl": reverse("project:project_colleague_add", kwargs={"id": project.id}),
                    "items": colleague__form(raw_data=request.POST),
                }
            })

        try:
            project__add_colleague(
                project.id, cleaned["user_mobile"], cleaned["percent"], as_admin=True,
            )
        except (ProjectError, ValueError) as e:
            response_msg(request, messages.ERROR, str(e))
            return redirect("project:project_detail", id=project.id)

        response_msg(request, messages.SUCCESS, "همکار اضافه شد")
        return redirect("project:project_detail", id=project.id)

    return render(request, "pages/review_panel/extra.html", {
        "data": {
            "pageTitle": f"افزودن همکار به «{project}»",
            "backUrl": reverse("project:project_detail", kwargs={"id": project.id}),
            "storeUrl": reverse("project:project_colleague_add", kwargs={"id": project.id}),
            "items": colleague__form(),
        }
    })


@is_admin_required
def project_colleague_delete(request, id, colleague_id):
    RequiredAccess(request, "ProjectUpdate")
    if request.method != "POST":
        return redirect("project:project_detail", id=id)

    try:
        project__remove_colleague(id, colleague_id, as_admin=True)
    except ProjectError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("project:project_detail", id=id)

    response_msg(request, messages.SUCCESS, "همکار حذف شد")
    return redirect("project:project_detail", id=id)


# ═══════════════════════════════════════════════════════════
# ATTACHMENT — Upload / Delete
# ═══════════════════════════════════════════════════════════
@is_admin_required
def project_attachment_upload(request, id):
    RequiredAccess(request, "ProjectUpdate")
    project = get_object_or_404(Project, id=id, status="pending")

    if request.method == "POST":
        cleaned, errors = attachment__clean__data(request.POST, request.FILES)
        if errors:
            for e in errors:
                response_msg(request, messages.ERROR, e)
            return render(request, "pages/review_panel/extra.html", {
                "data": {
                    "pageTitle": f"افزودن پیوست به «{project}»",
                    "backUrl": reverse("project:project_detail", kwargs={"id": project.id}),
                    "storeUrl": reverse("project:project_attachment_upload", kwargs={"id": project.id}),
                    "items": attachment__form(raw_data=request.POST),
                }
            })

        try:
            review_panel.validate_upload(cleaned["file"], pdf=cleaned["file_type"] == "Invoice", limit=20)
            project__upload_attachment(
                project.id, request.user,
                file_type=cleaned["file_type"],
                upload=cleaned["file"],
                file_size=cleaned["file_size"],
                mime_type=cleaned["mime_type"],
                as_admin=True,
            )
        except (ProjectError, ValueError) as e:
            response_msg(request, messages.ERROR, str(e))
            return redirect("project:project_detail", id=project.id)
        except Exception:
            logger.exception("attachment_upload failed id=%s", id)
            response_msg(request, messages.ERROR, "خطا در آپلود فایل")
            return redirect("project:project_detail", id=project.id)

        response_msg(request, messages.SUCCESS, "پیوست اضافه شد")
        return redirect("project:project_detail", id=project.id)

    return render(request, "pages/review_panel/extra.html", {
        "data": {
            "pageTitle": f"افزودن پیوست به «{project}»",
            "backUrl": reverse("project:project_detail", kwargs={"id": project.id}),
            "storeUrl": reverse("project:project_attachment_upload", kwargs={"id": project.id}),
            "items": attachment__form(),
        }
    })


@is_admin_required
def project_attachment_delete(request, id, attachment_id):
    RequiredAccess(request, "ProjectUpdate")
    if request.method != "POST":
        return redirect("project:project_detail", id=id)

    try:
        project__remove_attachment(id, attachment_id, as_admin=True)
    except ProjectError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("project:project_detail", id=id)

    response_msg(request, messages.SUCCESS, "پیوست حذف شد")
    return redirect("project:project_detail", id=id)