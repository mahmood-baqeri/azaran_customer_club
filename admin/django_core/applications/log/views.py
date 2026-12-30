from django.core.cache import cache
from datetime import datetime, time, timedelta

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import never_cache

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.user.member_panel import parse_date, jalali
from .models import RequestLog


def midnight(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def actor(log):
    if log.user:
        return log.user.get_full_name().strip() or log.user.mobile or "بدون نام"
    return "حساب حذف‌شده" if log.is_authenticated else "مهمان"


def filter_options():
    # Only metadata is cached. Rows and live counters are never cached.
    key = "manager:log:filter-options:v1"
    try:
        options = cache.get(key)
    except Exception:
        options = None
    if options is None:
        options = {
            "methods": list(RequestLog.objects.order_by("method").values_list("method", flat=True).distinct()),
            "modules": list(RequestLog.objects.exclude(module__isnull=True).exclude(module="")
                            .order_by("module").values_list("module", flat=True).distinct()),
        }
        try:
            cache.set(key, options, 60)
        except Exception:
            pass
    return options


@never_cache
@is_admin_required
def index(request):
    RequiredAccess(request, "LogRead")
    params = request.GET
    logs = RequestLog.objects.all()
    term = params.get("q", "").strip()
    if term:
        search = Q()
        for field in ("user__first_name", "user__last_name", "user__mobile", "ip",
                      "path", "view_name", "module", "action", "os", "device", "browser"):
            search |= Q(**{field + "__icontains": term})
        logs = logs.filter(search)
    for key in ("method", "module"):
        if params.get(key):
            logs = logs.filter(**{key: params[key].upper() if key == "method" else params[key]})
    if params.get("success") in ("0", "1"):
        logs = logs.filter(success=params["success"] == "1")
    if params.get("status") in ("2", "3", "4", "5"):
        low = int(params["status"]) * 100
        logs = logs.filter(status_code__gte=low, status_code__lt=low + 100)
    error = ""
    try:
        start = parse_date(params["from"]) if params.get("from") else None
        end = parse_date(params["to"]) if params.get("to") else None
        if start and end and start > end:
            error = "تاریخ شروع باید پیش از تاریخ پایان یا برابر آن باشد."
        if start:
            logs = logs.filter(created__gte=midnight(start))
        if end:
            logs = logs.filter(created__lt=midnight(end + timedelta(days=1)))
    except (ValueError, OverflowError, TypeError):
        error = "تاریخ معتبر وارد کنید، مانند ۱۴۰۴/۰۲/۱۵"
    if error:
        logs = logs.none()

    sizes = (10, 20, 50, 100)
    size = next((n for n in sizes if str(n) == params.get("count")), 10)
    order = "" if params.get("sort") == "asc" else "-"
    rows = logs.select_related("user").only(
        "user__first_name", "user__last_name", "user__mobile", "is_authenticated",
        "created", "action", "method", "module", "path", "status_code", "success",
        "duration_ms", "ip", "browser", "device",
    ).order_by(order + "created", order + "id")
    today = timezone.localdate()
    stats = RequestLog.objects.aggregate(
        total=Count("pk"), today=Count("pk", filter=Q(created__gte=midnight(today))),
        week=Count("pk", filter=Q(created__gte=midnight(today - timedelta(days=6)))),
        failed=Count("pk", filter=Q(success=False)),
        guests=Count("pk", filter=Q(is_authenticated=False)),
    )
    paginator = Paginator(rows, size)
    if not any(params.get(k) for k in ("q", "method", "module", "success", "status", "from", "to")):
        paginator.count = stats["total"]
    page = paginator.get_page(params.get("page"))
    for row in page:
        row.actor = actor(row)
        row.safe_path = row.path.partition("?")[0]
    return render(request, "pages/logs.html", {
        "page": page, "sizes": sizes, "error": error,
        "cards": zip(("کل درخواست‌ها", "امروز", "۷ روز اخیر", "ناموفق", "مهمان"), stats.values()),
        **filter_options(),
    })


@never_cache
@is_admin_required
def details(request, id):
    RequiredAccess(request, "LogRead")
    log = get_object_or_404(RequestLog.objects.select_related("user"), pk=id)
    fields = ("id", "user_id", "is_authenticated", "method", "view_name", "module",
              "action", "status_code", "success", "ip", "browser", "os", "device",
              "is_ajax", "is_api", "duration_ms")
    data = {field: getattr(log, field) for field in fields}
    data.update(user=actor(log), path=log.path.partition("?")[0],
                created=jalali(log.created) + timezone.localtime(log.created).strftime(" %H:%M:%S"))
    return JsonResponse(data)
