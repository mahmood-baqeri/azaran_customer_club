from django.shortcuts import get_object_or_404, render
from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from .. import panel
from ..models import UserScoreLog


@is_admin_required
def log_index(request):
    RequiredAccess(request, "ScoreLogRead")
    return panel.listing(request, "log")


@is_admin_required
def log_export(request):
    RequiredAccess(request, "ScoreLogRead")
    return panel.export(request, "log")


@is_admin_required
def log_detail(request, id):
    RequiredAccess(request, "ScoreLogRead")

    log = get_object_or_404(
        UserScoreLog.objects.select_related("user", "created_by", "reverses_log"),
        id=id,
    )
    reversals = log.reversal_logs.select_related("created_by").all()
    user_recent = (
        UserScoreLog.objects
        .filter(user=log.user)
        .exclude(pk=log.pk)
        .order_by("-created_at")[:10]
    )

    return render(request, "pages/score/log_detail.html", {
        "log": log,
        "reversals": reversals,
        "user_recent": user_recent,
    })