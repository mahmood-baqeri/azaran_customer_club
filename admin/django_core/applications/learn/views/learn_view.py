# Path: applications/learn/views/learn_view.py

# applications/learn/views/learn_view.py

import logging

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect
from django.utils import timezone

from applications.core.decorators import is_admin_required
from applications.core.panel_excel import write_sheet
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg

from ..repositories import learn__delete, learn__toggle_active
from .video_views import filtered_videos

logger = logging.getLogger(__name__)


@is_admin_required
def learn_export(request):
    RequiredAccess(request, "LearnRead")
    videos = filtered_videos(request.GET)
    headers = ["#", "عنوان", "مخاطب", "دسته", "وضعیت", "تاریخ ایجاد"]
    rows = (
        [item.pk, item.title, item.get_audience_display(),
         item.category.title if item.category else "", item.publication_status,
         item.created_at.strftime("%Y-%m-%d %H:%M") if item.created_at else ""]
        for item in videos.iterator(chunk_size=500)
    )
    filename = f"learns_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return write_sheet(response, "آموزش‌ها", headers, rows)


@is_admin_required
def learn_delete(request, id):
    RequiredAccess(request, "LearnDelete")
    if request.method != "POST":
        return redirect("app_learn:learn_index")

    try:
        learn__delete(id)
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_learn:learn_detail", id=id)
    except Exception:
        logger.exception("learn_delete failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در حذف")
        return redirect("app_learn:learn_detail", id=id)

    response_msg(request, messages.SUCCESS, "آموزش حذف شد")
    return redirect("app_learn:learn_index")


# ═══════════════════════════════════════════════════════════
# TOGGLE ACTIVE
# ═══════════════════════════════════════════════════════════
@is_admin_required
def learn_toggle_active(request, id):
    RequiredAccess(request, "LearnUpdate")
    if request.method != "POST":
        return redirect("app_learn:learn_detail", id=id)

    try:
        is_active = learn__toggle_active(id)
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_learn:learn_detail", id=id)

    response_msg(
        request, messages.SUCCESS,
        "آموزش فعال شد" if is_active else "آموزش غیرفعال شد",
    )
    return redirect("app_learn:learn_detail", id=id)