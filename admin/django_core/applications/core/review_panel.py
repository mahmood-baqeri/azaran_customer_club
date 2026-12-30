"""Shared read-only data and validation for the two manager review screens."""
from pathlib import Path

from applications.core.panel_queries import counted_page, day_bound
from django.http import JsonResponse
from django.db.models import CharField, Count, OuterRef, Q, Subquery, Value
from django.db.models.functions import Cast, Concat
from PIL import Image

from applications.score.models import UserScoreLog
from applications.user.member_panel import digits, parse_date
from applications.user.models import User


def filtered(qs, params, project, *, include_status=True):
    term = digits(params.get("q", "").strip())[:150]
    if term:
        qs = qs.annotate(person=Concat("user__first_name", Value(" "), "user__last_name"))
        match = Q(person__icontains=term) | Q(user__mobile__icontains=term) | Q(user__referral_code__icontains=term)
        if term.isdecimal() and len(term) <= 18:
            match |= Q(id=int(term))
        if project:
            match |= Q(title__icontains=term) | Q(address__icontains=term) | Q(owner_mobile__icontains=term)
        else:
            match |= Q(invoice_number__icontains=term) | Q(shop_name__icontains=term) | Q(seller_phone__icontains=term)
        qs = qs.filter(match)
    status = params.get("status")
    if include_status and status in ("pending", "approved", "rejected"):
        qs = qs.filter(status=status)
    if project:
        kind = params.get("type")
        if kind in ("water", "gas"):
            qs = qs.filter(type=kind)
        if params.get("team") in ("yes", "no"):
            active = qs.model._meta.get_field("colleagues").related_model.objects.filter(
                project_id=OuterRef("pk"), is_active=True
            )
            from django.db.models import Exists
            qs = qs.alias(has_team=Exists(active)).filter(has_team=params["team"] == "yes")
    else:
        for name, lookup in (("amount_min", "amount__gte"), ("amount_max", "amount__lte")):
            amount = digits(params.get(name, "").strip())
            if amount:
                if not amount.isdecimal() or len(amount) > 18:
                    return qs.none()
                qs = qs.filter(**{lookup: int(amount)})
    for name, lookup in (("created_from", "gte"), ("created_to", "lte")):
        if params.get(name):
            try:
                qs = day_bound(qs, "created_at", parse_date(params[name]), end=lookup == "lte")
            except (ValueError, OverflowError):
                return qs.none()
    orders = {"asc": "created_at"}
    if not project:
        orders.update(amount_asc="amount", amount_desc="-amount")
    return qs.order_by(orders.get(params.get("sort"), "-created_at"), "-pk")


def scored(qs, project):
    logs = UserScoreLog.objects.filter(
        transaction_code="PROJECT" if project else "INVOICE",
        reference_type="project" if project else "factor",
        reference_id=Cast(OuterRef("pk"), CharField()), user_id=OuterRef("user_id"),
        direction="earned",
    ).order_by("-pk")
    return qs.annotate(points=Subquery(logs.values("amount")[:1]))


def listing(request, qs, project):
    counts = qs.aggregate(total=Count("pk"), **{
        name: Count("pk", filter=Q(status=name)) for name in ("pending", "approved", "rejected")
    })
    status = request.GET.get("status", "")
    if status in ("pending", "approved", "rejected"):
        qs = qs.filter(status=status)
    else:
        status = ""
    if project:
        from django.db.models.functions import Coalesce
        team = qs.model._meta.get_field("colleagues").related_model.objects.filter(
            project_id=OuterRef("pk"), is_active=True
        ).order_by().values("project_id").annotate(n=Count("pk"))
        qs = qs.annotate(team_size=Coalesce(Subquery(team.values("n")), 0))
    else:
        qs = scored(qs, False)
    sizes = (10, 20, 50, 100, 200)
    size = request.GET.get("count", "")
    count = int(size) if size in {str(n) for n in sizes} else 20
    page = counted_page(qs, count, request.GET.get("page"), counts[status or "total"])
    return dict(is_project=project, page=page, counts=counts, state=status, sizes=sizes,
                params=request.GET, filtered=any(request.GET.get(k) for k in (
                    "type", "team", "created_from", "created_to", "amount_min", "amount_max", "sort"
                )))


def owners(project):
    return User.objects.filter(
        is_active=True, deleted_at__isnull=True, is_staff=False, is_superuser=False,
        nature="executive" if project else "seller",
    ).only("id", "first_name", "last_name", "mobile").order_by("first_name", "last_name", "pk")


def selected_owner(post, project):
    key = digits(post.get("user", "").strip())
    if not key.isdecimal() or len(key) > 18:
        return None
    return owners(project).filter(pk=int(key)).first()


def normalize(post, date_field):
    values = post.copy()
    for name in ("owner_mobile", "unit_count", "amount", "number_water_taps", "number_gas_taps",
                 "number_connections", "pipe_length", "seller_phone", "percent", "user_mobile"):
        if name in values:
            value = digits(values[name].strip())
            if value and (not value.isdecimal() or len(value) > 12):
                raise ValueError("مقادیر تعداد، تلفن و مبلغ باید عددی باشند.")
            if name not in ("seller_phone", "owner_mobile", "user_mobile") and value and int(value) > 2147483647:
                raise ValueError("مقدار عددی خارج از محدوده است.")
            values[name] = value
    if values.get(date_field):
        try:
            day = parse_date(values[date_field].split("T")[0])
        except (ValueError, OverflowError):
            raise ValueError("تاریخ معتبر وارد کنید.") from None
        values[date_field] = day.isoformat()
    return values


def validate_upload(upload, *, pdf=False, limit=10):
    if not upload or not upload.size or upload.size > limit * 1024 * 1024:
        raise ValueError(f"فایل خالی است یا بیش از {limit} مگابایت حجم دارد.")
    suffix = Path(upload.name).suffix.lower()
    try:
        if pdf and suffix == ".pdf" and upload.read(5) == b"%PDF-":
            return
        expected = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
        upload.seek(0)
        with Image.open(upload) as image:
            if image.format != expected.get(suffix) or image.width * image.height > 40000000:
                raise ValueError
            image.verify()
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("فایل معتبر نیست. تصویر JPG، PNG یا WebP انتخاب کنید." if not pdf else
                         "فایل معتبر نیست. تصویر JPG، PNG، WebP یا PDF انتخاب کنید.") from None
    finally:
        upload.seek(0)


def manual_score(post):
    raw = digits(post.get("points", "").strip())
    if not raw.isdecimal() or len(raw) > 10 or not 1 <= int(raw) <= 2147483647:
        raise ValueError("برای تأیید، امتیاز را به صورت عدد صحیح مثبت وارد کنید.")
    return int(raw)


def owner_results(request, project):
    term = digits(request.GET.get("member", "").strip())[:80]
    results = []
    if len(term) >= 3:
        matches = owners(project).annotate(
            person=Concat("first_name", Value(" "), "last_name")
        ).filter(Q(person__icontains=term) | Q(mobile__startswith=term) | Q(referral_code__iexact=term))
        results = [{"id": row.pk, "label": f"{row.full_name} · {row.mobile}"} for row in matches[:20]]
    return JsonResponse({"results": results}, headers={"Cache-Control": "private, no-store"})
