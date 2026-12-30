"""Small independent counters, evaluated in one database round trip."""
from django.db.models import Count, Value


def panel_counts(**queries):
    # Constant labels avoid grouping by a model field. UNION ALL preserves
    # zero counts and lets each branch use its own table and filters.
    parts = [
        qs.order_by().values(counter_key=Value(name)).annotate(counter_total=Count("pk"))
        .values_list("counter_key", "counter_total")
        for name, qs in queries.items()
    ]
    if not parts:
        return {}
    return dict(parts[0].union(*parts[1:], all=True))


def counted_page(rows, size, number, total):
    """Reuse the total from the same filtered status tabs, before annotations."""
    from django.core.paginator import Paginator
    paginator = Paginator(rows, size)
    paginator.count = total
    return paginator.get_page(number)


def day_bound(rows, field, day, *, end=False):
    """Keep the timestamp column bare so a range can use its index."""
    from datetime import date, datetime, time, timedelta
    from django.utils import timezone
    if end:
        if day == date.max:
            return rows
        day += timedelta(days=1)
    boundary = timezone.make_aware(datetime.combine(day, time.min))
    return rows.filter(**{field + ("__lt" if end else "__gte"): boundary})
