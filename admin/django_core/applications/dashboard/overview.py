"""Read-only aggregates for the manager home page."""
from datetime import timedelta

import jdatetime
from django.db.models import Avg, Count, F, Min, Q, Sum, Value
from django.db.models.functions import Concat
from django.utils import timezone

from applications.challenge.models import Attempt
from applications.factor.models import Factor
from applications.faq.models import FAQ, Answer
from applications.gallery.models import Gallery
from applications.gift.models import GiftOrder
from .traffic import traffic
from applications.core.panel_queries import panel_counts
from applications.project.models import Project
from applications.review.models import ReviewAnswer, ReviewTopic
from applications.score.models import UserScoreLog
from applications.support.models import Support
from applications.user.models import JobCertificate, User, UserInvitation


def percent(value, total):
    return round(100 * value / total, 1) if total else 0


def elapsed_days(duration):
    return round(duration.total_seconds() / 86400, 2) if duration is not None else None


def activity(query, role, start, active, **extra):
    counts = query.aggregate(
        **extra,
        approved=Count("pk", filter=Q(status="approved")),
        rejected=Count("pk", filter=Q(status="rejected")),
        pending=Count("pk", filter=Q(status="pending")),
        authors=Count("user", distinct=True),
        recent=Count("user", distinct=True, filter=Q(
            created_at__gte=start, user__nature=role, user__in=active,
        )),
        duration=Avg(F("approved_at") - F("created_at"), filter=Q(
            status="approved", created_at__gte=start, approved_at__gte=F("created_at"),
        )),
    )
    duration = counts.pop("duration")
    counts["hours"] = round(duration.total_seconds() / 3600, 1) if duration is not None else None
    counts["days"] = elapsed_days(duration)
    return counts


def score_panel(members, access, params, now):
    logs = UserScoreLog.objects.filter(direction="earned", user__in=members)
    result = {}
    if "UserRead" in access and "ScoreLogRead" in access:
        leaders = logs.filter(created_at__gte=now - timedelta(days=7)).values(
            "user_id"
        ).annotate(points=Sum("amount")).order_by("-points", "user_id")[:10]
        rows = list(leaders)
        users = members.in_bulk([row["user_id"] for row in rows])
        result["leaders"] = [
            (users[row["user_id"]], row["points"]) for row in rows if row["user_id"] in users
        ]
        term = params.get("member", "").strip()[:60]
        if term:
            result["term"] = term
            result["matches"] = members.annotate(
                display=Concat("first_name", Value(" "), "last_name")
            ).filter(Q(display__icontains=term) | Q(referral_code__iexact=term)
                     | Q(mobile=term)).order_by("pk")[:8]
        key = params.get("member_id", "")
        if key.isascii() and key.isdigit() and len(key) <= 18:
            selected = members.filter(pk=int(key)).first()
            if selected:
                result["selected"] = selected
                logs = logs.filter(user=selected)
    if params.get("source") == "30":
        logs = logs.filter(created_at__gte=now - timedelta(days=30))
    sources = list(logs.values("transaction_code").annotate(
        amount=Sum("amount")
    ).order_by("-amount", "transaction_code"))
    total = sum(row["amount"] for row in sources)
    labels = dict(UserScoreLog.TransactionCode.choices)
    result["total"] = total
    result["sources"] = [
        (labels.get(row["transaction_code"], row["transaction_code"]), row["amount"],
         percent(row["amount"], total), percent(row["amount"], sources[0]["amount"])) for row in sources
    ]
    return result


def gift_panel(now, days):
    orders = GiftOrder.objects.filter(status__in=["approved", "preparing", "shipped", "delivered"])
    shipped = orders.filter(status__in=["shipped", "delivered"])
    stats = shipped.aggregate(sent=Count("pk"), first=Min("created_at"), cost=Sum("total_azar_value"))
    first = stats.pop("first")
    months = (now.year - first.year) * 12 + now.month - first.month + 1 if first else 1
    stats["monthly"] = round(stats["sent"] / max(months, 1), 1)
    stats["cost"] = stats["cost"] or 0
    stats["average"] = round(stats["cost"] / stats["sent"]) if stats["sent"] else 0
    popular = list(orders.filter(created_at__gte=now - timedelta(days=days)).values(
        "gift_id", "gift__title"
    ).annotate(count=Count("pk")).order_by("-count", "gift_id")[:5])
    for row in popular:
        row["width"] = percent(row["count"], popular[0]["count"])
    dispatches = shipped.filter(created_at__gte=now - timedelta(days=days)).annotate(
        dispatched=Min("logs__created_at", filter=Q(logs__to_status="shipped"))
    ).filter(dispatched__gte=F("created_at"))
    stats["days"] = elapsed_days(dispatches.aggregate(
        duration=Avg(F("dispatched") - F("created_at"))
    )["duration"])
    stats["popular"] = popular
    return stats


def overview(params, access):
    now = timezone.now()
    windows = {key: int(params.get(key)) if params.get(key) in ("7", "30") else default
               for key, default in (("recent", 7), ("period", 30), ("gifts", 30), ("docs", 30), ("funnel", 7))}
    windows["source"] = 30 if params.get("source") == "30" else "all"
    members = User.objects.filter(deleted_at__isnull=True, is_staff=False, is_superuser=False).exclude(nature="manager")
    active = members.filter(is_active=True)
    stats = members.aggregate(
        total=Count("pk"), active=Count("pk", filter=Q(is_active=True)),
        new=Count("pk", filter=Q(date_joined__gte=now - timedelta(days=windows["recent"]))),
        executives=Count("pk", filter=Q(nature="executive", is_active=True)),
        sellers=Count("pk", filter=Q(nature="seller", is_active=True)),
    )
    stats["inactive"] = stats["total"] - stats["active"]
    stats["ordinary"] = stats["active"] - stats["executives"] - stats["sellers"]
    for field in ("executives", "sellers", "ordinary", "active", "inactive"):
        stats[field + "_pct"] = percent(stats[field], stats["total" if field in ("active", "inactive") else "active"])
    stats["second_stop"] = percent(stats["executives"] + stats["sellers"], stats["active"])
    start = now - timedelta(days=windows["period"])
    projects = activity(Project.objects.exclude(status="draft"), "executive", start, active)
    local_now = timezone.localtime(now)
    today = jdatetime.date.fromgregorian(date=local_now.date()).aslocale(jdatetime.FA_LOCALE)
    month_start = (local_now - timedelta(days=today.day - 1)).replace(
        hour=0, minute=0, second=0, microsecond=0,
    )
    factors = activity(
        Factor.objects.all(), "seller", start, active,
        monthly=Count("pk", filter=Q(created_at__gte=month_start, created_at__lte=now)),
    )
    factors["report_date"] = today.strftime("%d %B %Y").translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
    projects["rate"] = percent(projects["recent"], stats["executives"])
    factors["rate"] = percent(factors["recent"], stats["sellers"])
    gallery = Gallery.objects.aggregate(published=Count("pk", filter=Q(status="approved")),
                                        pending=Count("pk", filter=Q(status="pending")))
    challenges = Attempt.objects.filter(result__isnull=False).aggregate(
        participants=Count("user", distinct=True), done=Count("pk"))
    invites = UserInvitation.objects.filter(invited_user__isnull=False).aggregate(
        total=Count("pk"), verified=Count("pk", filter=Q(invited_user__in=JobCertificate.objects.filter(
            is_verified=True).values("user_id"))))
    questions = FAQ.objects.aggregate(total=Count("pk"), pending=Count("pk", filter=Q(is_active=False, rejection_reason="")))
    totals = panel_counts(
        answers=Answer.objects.filter(is_active=False, rejection_reason=""),
        reviews=ReviewAnswer.objects.all(),
        topics=ReviewTopic.objects.all(),
        pending_gifts=GiftOrder.objects.filter(status="pending"),
        tickets=Support.objects.filter(status="open"),
    )
    questions["pending"] += totals.pop("answers")
    documents = JobCertificate.objects.aggregate(
        pending=Count("pk", filter=Q(is_verified=False, rejection_reason="")),
        duration=Avg(F("verified_at") - F("created_at"), filter=Q(
            is_verified=True, verified_at__gte=F("created_at"),
            created_at__gte=now - timedelta(days=windows["docs"]),
        )),
    )
    return {
        "web": traffic(now, windows["funnel"]), "doc_days": elapsed_days(documents["duration"]),
        "pageTitle": "داشبورد", "windows": windows, "members": stats, "projects": projects,
        "factors": factors, "score": score_panel(members, access, params, now),
        "gifts": gift_panel(now, windows["gifts"]), "gallery": gallery,
        "challenges": challenges, "invites": invites, "questions": questions,
        **totals,
        "documents": documents["pending"],

    }
