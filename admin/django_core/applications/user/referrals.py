"""Manager read model for registrations by referral code."""
from django.core.paginator import Paginator
from django.db.models import Case, CharField, Exists, OuterRef, Q, Subquery, Value, When
from django.db.models.functions import Cast, Concat
from django.shortcuts import render
from django.views.decorators.http import require_GET

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.score.models import ScoreRule, UserScoreLog
from .member_panel import digits
from .models import JobCertificate, UserInvitation


TABS = (
    ("all", "همه"),
    ("pending", "در انتظار بررسی"),
    ("approved", "تأیید شده"),
    ("followup", "نیازمند پیگیری"),
)


def registrations(query="", status="all"):
    docs = JobCertificate.objects.filter(user_id=OuterRef("invited_user_id"))
    rewards = UserScoreLog.objects.filter(
        user_id=OuterRef("inviter_id"), transaction_code="REFERRAL",
        direction="earned", reference_type="invitation",
        reference_id=Concat(Cast(OuterRef("pk"), CharField()), Value(":inviter")),
    ).order_by()
    rows = UserInvitation.objects.filter(
        invited_user__isnull=False, invited_user__deleted_at__isnull=True,
        inviter__deleted_at__isnull=True,
    ).select_related("inviter", "invited_user").annotate(
        doc_state=Case(
            When(Exists(docs.filter(is_verified=True)), then=Value("approved")),
            When(Exists(docs.filter(is_verified=False, rejection_reason="")), then=Value("pending")),
            default=Value("followup"), output_field=CharField(),
        ),
        has_documents=Exists(docs),
        awarded=Subquery(rewards.values("amount")[:1]),
    )
    if query:
        rows = rows.alias(
            sender=Concat("inviter__first_name", Value(" "), "inviter__last_name"),
            colleague=Concat("invited_user__first_name", Value(" "), "invited_user__last_name"),
        ).filter(
            Q(sender__icontains=query) | Q(colleague__icontains=query)
            | Q(inviter__referral_code__icontains=query)
            | Q(inviter__mobile__icontains=query) | Q(invited_user__mobile__icontains=query)
        )
    if status != "all":
        rows = rows.filter(doc_state=status)
    return rows.order_by("-created_at", "-pk")


@is_admin_required
@require_GET
def index(request):
    RequiredAccess(request, "UserRead")
    query = digits(request.GET.get("q", "").strip())[:100]
    status = request.GET.get("status", "all")
    if status not in dict(TABS):
        status = "all"
    page = Paginator(registrations(query, status), 20).get_page(request.GET.get("page"))
    default_points = ScoreRule.objects.filter(
        code="REFERRAL", is_active=True, calc_type=ScoreRule.CalcType.FIXED,
    ).values_list("default_amount", flat=True).first()
    return render(request, "pages/user/referrals.html", {
        "query": query, "tabs": TABS, "state": status, "page": page,
        "default_points": default_points,
    })
