from uuid import uuid4, UUID
from django.shortcuts import get_object_or_404, render
from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from .. import panel
from django.contrib import messages
from django.shortcuts import redirect
from applications.core.utils import response_msg
from applications.user.member_panel import digits
from applications.user.models import User
from ..clean_data import score_adjust__clean__data
from ..models import UserScoreLog
from ..repositories import score__adjust


@is_admin_required
def user_score_index(request):
    RequiredAccess(request, "UserScoreRead")
    return panel.listing(request, "user_score")


@is_admin_required
def user_score_export(request):
    RequiredAccess(request, "UserScoreRead")
    return panel.export(request, "user_score")


@is_admin_required
def user_score_detail(request, user_id):
    RequiredAccess(request, "UserScoreRead")

    user = get_object_or_404(
        User.objects.select_related("relation_score"),
        id=user_id,
    )
    score = user.get_score  # ممکن است None باشد
    logs = (
        UserScoreLog.objects
        .filter(user=user)
        .select_related("created_by")
        .order_by("-created_at")[:50]
    )

    return render(request, "pages/score/user_score_detail.html", {
        "target_user": user,
        "score": score,
        "logs": logs,
        "log_count_total": UserScoreLog.objects.filter(user=user).count(),
    })


# ═══════════════════════════════════════════════════════════
# ADJUST — تنظیم دستی
# ═══════════════════════════════════════════════════════════
@is_admin_required
def user_score_adjust(request, user_id):
    RequiredAccess(request, "UserScoreAdjust")
    target = get_object_or_404(User.objects.select_related("relation_score"), pk=user_id)
    errors = []
    token = uuid4().hex
    if request.method == "POST":
        values = request.POST.copy()
        values["amount"] = digits(values.get("amount", "").strip())
        if not values["amount"].isdecimal() or len(values["amount"]) > 10:
            values["amount"] = ""
        clean, errors = score_adjust__clean__data(values)
        try:
            token = UUID(values.get("token", "")).hex
        except ValueError:
            errors.append("فرم را دوباره باز کنید.")
        if not errors:
            try:
                score__adjust(target, changed_by=request.user, token=token, **clean)
            except ValueError as exc:
                errors.append(str(exc))
            else:
                response_msg(request, messages.SUCCESS, "اصلاح امتیاز ثبت شد.")
                return redirect("app_score:user_score_detail", user_id=target.pk)
    return render(request, "pages/score/adjust.html", dict(
        target=target, errors=errors, token=token, values=request.POST))
