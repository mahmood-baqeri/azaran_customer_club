from applications.core.panel_queries import counted_page, day_bound
from django.db.models import Count, Exists, OuterRef, Q, Subquery, Value
from django.db.models.functions import Concat

from applications.setting.models import City
from applications.user.member_panel import digits, parse_date
from .models import Gallery, GalleryLike, GalleryReview


def filtered(params, *, export=False):
    qs = Gallery.objects.select_related("user", "city", "province")
    chips = []
    term = digits(params.get("q", "").strip())[:150]
    if term:
        qs = qs.alias(person=Concat("user__first_name", Value(" "), "user__last_name"))
        match = (Q(person__icontains=term) | Q(user__mobile__icontains=term)
                 | Q(user__referral_code__icontains=term) | Q(caption__icontains=term)
                 | Q(location__icontains=term) | Q(city__name__icontains=term)
                 | Q(province__name__icontains=term))
        if term.isdecimal() and len(term) <= 18:
            match |= Q(pk=int(term))
        qs = qs.filter(match)
    nature = params.get("nature")
    if nature in ("seller", "executive"):
        qs = qs.filter(user_nature=nature)
        chips.append("فروشندگان" if nature == "seller" else "مجریان")
    city = params.get("city")
    if city:
        if not city.isdecimal() or len(city) > 18:
            raise ValueError("شهر معتبر انتخاب کنید.")
        selected = City.objects.filter(pk=int(city)).first()
        if not selected:
            raise ValueError("شهر پیدا نشد.")
        qs = qs.filter(city=selected)
        chips.append(selected.name)
    likes = params.get("has_likes")
    if likes in ("0", "1"):
        qs = qs.alias(liked=Exists(GalleryLike.objects.filter(gallery=OuterRef("pk")))).filter(liked=likes == "1")
        chips.append("دارای پسند" if likes == "1" else "بدون پسند")
    start = None
    for name, lookup, title in (("created_from", "gte", "از "), ("created_to", "lte", "تا ")):
        if not params.get(name):
            continue
        try:
            day = parse_date(params[name])
        except (ValueError, OverflowError):
            raise ValueError("تاریخ معتبر وارد کنید.") from None
        if start and day < start:
            raise ValueError("پایان بازه نمی‌تواند قبل از شروع باشد.")
        start = day
        chips.append(title + params[name])
        qs = day_bound(qs, "created_at", day, end=lookup == "lte")
    counts = {} if export else qs.aggregate(total=Count("pk"), **{
        status: Count("pk", filter=Q(status=status)) for status in Gallery.Status.values
    })
    status = params.get("status")
    if status in Gallery.Status.values:
        qs = qs.filter(status=status)
    if export or params.get("sort") in ("likes_desc", "likes_asc"):
        qs = qs.annotate(like_count=Count("likes"))
    else:
        from django.db.models.functions import Coalesce
        likes = GalleryLike.objects.filter(gallery_id=OuterRef("pk")).order_by().values("gallery_id").annotate(n=Count("pk"))
        qs = qs.annotate(like_count=Coalesce(Subquery(likes.values("n")), 0))
    ordering = {"asc": ("created_at", "pk"), "likes_desc": ("-like_count", "-created_at", "-pk"),
                "likes_asc": ("like_count", "-created_at", "-pk")}
    sort = params.get("sort")
    if sort in ordering:
        chips.append({"asc":"قدیمی‌ترین", "likes_desc":"بیشترین پسند", "likes_asc":"کمترین پسند"}[sort])
    if export:
        last = GalleryReview.objects.filter(gallery_id=OuterRef("pk")).order_by("-pk")
        qs = qs.annotate(points=Subquery(last.values("points")[:1]))
    return qs.order_by(*ordering.get(sort, ("-created_at", "-pk"))), counts, chips


def listing(params):
    error = ""
    try:
        qs, counts, chips = filtered(params)
    except ValueError as exc:
        qs, counts, chips = Gallery.objects.none(), dict.fromkeys(["total", *Gallery.Status.values], 0), []
        error = str(exc)
    sizes = (5, 10, 20, 50)
    size = next((n for n in sizes if str(n) == params.get("count")), 20)
    cities = City.objects.filter(gallery_posts__isnull=False).select_related("province").distinct().order_by("name", "pk")
    state = params.get("status") if params.get("status") in Gallery.Status.values else ""
    return dict(page=counted_page(qs, size, params.get("page"), counts[state or "total"]), sizes=sizes, params=params,
                state=state,
                cities=cities, chips=chips, counts=counts, error=error)
