"""Aggregated web estimates. Never expose request identifiers or raw URLs."""
from collections import Counter, defaultdict
from datetime import timedelta
from urllib.parse import urlsplit

import jdatetime
from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone

from applications.log.models import RequestLog


PAGES = {
    "": "صفحه اصلی", "projects": "پروژه‌ها", "factors": "فاکتورها",
    "projects/create": "ثبت پروژه", "factors/create": "ثبت فاکتور",
    "gallery": "گالری", "weekly-challenges": "چالش روز", "gifts": "ویترین هدایا",
    "profile": "پروفایل", "profile-completion": "اطلاعات کاربری", "support": "پشتیبانی",
    "faq": "پرسش از اهل فن", "review": "نظرسنجی", "scores": "امتیازات",
    "invitations": "دعوت همکار", "learn": "آموزش", "notifications": "اعلان‌ها",
    "level": "سطح و مزایا", "promotions": "اقلام تبلیغاتی", "visits": "بازدید کارخانه",
}
STAGES = ("ورود به فرم", "اطلاعات پروژه", "مرحلهٔ همکاران", "بارگذاری تصاویر", "ثبت نهایی")


def traffic(now, window):
    midnight = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)
    key = f"manager:traffic:v18:{midnight.date()}:{window}"
    result = cache.get(key)
    if result is not None:
        return result
    start = midnight - timedelta(days=window - 1)
    first = midnight.date() - timedelta(days=6)
    daily = defaultdict(set)
    popular, previous, progress = Counter(), {}, {}
    rows = RequestLog.objects.filter(
        created__range=(start, now), is_api=True, success=True, status_code__range=(200, 299)
    ).exclude(method="OPTIONS")
    if window > 7:
        # Older rows contribute only to the project funnel, never daily visits.
        rows = rows.filter(Q(created__gte=midnight - timedelta(days=6)) |
                           Q(referer__contains="projects/create") |
                           Q(method="POST", path__contains="/projects/"))
    rows = rows.order_by("created", "pk").values_list(
        "created", "user_id", "session_key", "ip", "user_agent", "referer", "path", "method"
    )
    for at, user, session, ip, agent, ref, path, method in rows.iterator(chunk_size=2000):
        if not (user or session or ip):
            continue
        visitor = user or session or (ip, agent)
        try:
            route = urlsplit(ref or "").path.strip("/")
        except ValueError:
            continue
        day = timezone.localdate(at)
        if day >= first and ref:
            page = route if route in PAGES else route.partition("/")[0]
            if page in PAGES:
                daily[day].add(visitor)
                last_page, last_seen = previous.get(visitor, (None, None))
                if route != last_page or at - last_seen >= timedelta(minutes=30):
                    popular[PAGES[page]] += 1
                previous[visitor] = route, at
        if route == "projects/create":
            progress.setdefault(visitor, 1)
        if method == "POST" and "/projects/" in path:
            action = path.rstrip("/").rsplit("/", 1)[-1]
            # Upload implies the optional team step was completed or skipped.
            level = {"create": 2, "update": 2, "lookup": 3, "colleagues": 3,
                     "attachments": 4, "batch": 4, "submit": 5}.get(action)
            if level and (route == "projects/create" or not ref):
                progress[visitor] = max(level, progress.get(visitor, 0))

    points = []
    high = max([len(v) for v in daily.values()] + [1])
    for i in range(7):
        day = first + timedelta(days=i)
        date = jdatetime.date.fromgregorian(date=day).aslocale(jdatetime.FA_LOCALE)
        count = len(daily[day])
        x = 12 + 48 * i
        points.append(dict(day=date.day, label=date.strftime("%d %B"), count=count,
                           x=x, left=round(x * 100 / 312, 2), y=round(62 - 51 * count / high, 2)))
    stages = []
    prior = len(progress)
    for i, label in enumerate(STAGES):
        count = sum(value > i for value in progress.values())
        share = round(100 * count / len(progress), 1) if progress else 0
        loss = round(100 * (prior - count) / prior, 1) if prior else 0
        stages.append(dict(label=label, count=count, share=share, loss=loss))
        prior = count
    top = popular.most_common(3)
    result = dict(points=points, last=points[-1], first=points[0], stages=stages,
                  popular=[(name, n, round(100 * n / top[0][1], 1)) for name, n in top])
    cache.set(key, result, 300)
    return result
