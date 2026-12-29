"""Shared filtering, paging and export for the manager's score reports."""
from django.core.paginator import Paginator
from django.db.models import Q, Value
from django.db.models.functions import Coalesce, Concat
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from applications.user.member_panel import digits, jalali, parse_date
from applications.user.models import User
from .models import ScoreRule, UserScoreLog as Log


SORT = {
    "user_score": {
        "balance_high": ("بیشترین مانده", "-balance"), "balance_low": ("کمترین مانده", "balance"),
        "earned_high": ("بیشترین کسب", "-earned"), "spent_high": ("بیشترین خرج", "-spent"),
        "earned_low": ("کمترین کسب", "earned"),
    },
    "log": {
        "desc": ("جدیدترین", "-created_at"), "asc": ("قدیمی‌ترین", "created_at"),
        "amount_desc": ("بیشترین تغییر", "-amount"), "amount_asc": ("کمترین تغییر", "amount"),
    },
    "rule": {
        "priority": ("اولویت", "priority"), "code_asc": ("کد صعودی", "code"),
        "code_desc": ("کد نزولی", "-code"), "amount_desc": ("بیشترین مقدار", "-default_amount"),
    },
}
TITLES = {"log": "لاگ امتیازگیری", "user_score": "امتیازات کاربران", "rule": "قواعد امتیاز"}
HEADERS = {
    "user_score": ["شناسه", "نام عضو", "کد عضو", "موبایل", "کل امتیاز کسب‌شده", "خرج‌شده", "مانده", "سطح"],
    "log": ["شناسه تراکنش", "تاریخ", "ساعت", "نام", "موبایل", "کد عضو", "نوع", "منبع", "شرح",
            "تغییر امتیاز", "مانده پس از ثبت", "مانده قبلی", "ثبت‌کننده", "نوع مرجع", "شناسه مرجع", "برگشت"],
    "rule": ["فعالیت", "کد", "شیوه محاسبه", "امتیاز", "وضعیت", "اولویت", "دوره", "سقف تعداد",
             "سقف امتیاز", "نیاز به مرجع", "نیاز به تأیید", "از", "تا", "شناسه", "نوع محاسبه قاعده", "مقدار پیش‌فرض"],
}
CODES = Log.TransactionCode.choices
TABS = [("all", "همه تراکنش‌ها"), ("earned", "کسب امتیاز"), ("spent", "خرج امتیاز"), ("adjust", "اصلاح امتیاز")]
ADJUST = Q(transaction_code__in=["ADMIN_ADJUST", "ORDER_REFUND"]) | Q(reverses_log__isnull=False)


def members():
    return User.objects.filter(deleted_at__isnull=True, is_staff=False, is_superuser=False).exclude(nature="manager")


def search(qs, text, log=False):
    if not text:
        return qs
    prefix = "user__" if log else ""
    qs = qs.alias(person=Concat(prefix + "first_name", Value(" "), prefix + "last_name"))
    match = Q(person__icontains=text)
    for name in ("mobile", "referral_code"):
        match |= Q(**{prefix + name + "__icontains": text})
    if text.isdecimal() and len(text) <= 18:
        match |= Q(pk=int(text))
        if log:
            match |= Q(user_id=int(text))
    if log:
        match |= (Q(reason__icontains=text) | Q(reference_id__icontains=text)
                  | Q(transaction_code__icontains=text)
                  | Q(transaction_code__in=[code for code, label in CODES if text in label]))
    return qs.filter(match)


def bounds(qs, params, field, key, chips):
    low = None
    for side, op, title in (("min", "gte", "حداقل "), ("max", "lte", "حداکثر ")):
        val = digits(params.get(side + "_" + key, "").strip())
        if not val:
            continue
        try:
            if len(val) > 11 or not val.removeprefix("-").isdecimal():
                raise ValueError
            value = int(val)
            if not -2147483648 <= value <= 2147483647 or (key == "amount" and value < 0):
                raise ValueError
        except ValueError:
            raise ValueError("محدوده را به صورت عدد صحیح معتبر وارد کنید.") from None
        if low is not None and value < low:
            raise ValueError("حداکثر نمی‌تواند از حداقل کمتر باشد.")
        low = value
        qs = qs.filter(**{field + "__" + op: value})
        chips.append(title + val)
    return qs


def report(params, kind):
    text = digits(params.get("q", "").strip())[:150]
    chips = []
    tab = params.get("tab", "all" if params.get("user") or params.get("filter2") else "earned")
    if tab not in dict(TABS):
        tab = "all"
    if kind == "user_score":
        qs = search(members(), text).select_related("relation_score").annotate(
            balance=Coalesce("relation_score__current_balance", 0),
            earned=Coalesce("relation_score__total_earned", 0), spent=Coalesce("relation_score__total_spent", 0))
        qs = bounds(qs, params, "balance", "balance", chips)
    elif kind == "log":
        qs = search(Log.objects.select_related("user", "created_by"), text, log=True)
        if tab == "adjust":
            qs = qs.filter(ADJUST)
        elif tab != "all":
            qs = qs.exclude(ADJUST).filter(direction=tab)
        uid = digits(params.get("user", "").strip())
        if uid:
            person = User.objects.filter(pk=int(uid)).first() if uid.isdecimal() and len(uid) <= 18 else None
            if not person:
                raise ValueError("عضو پیدا نشد.")
            chips.append(person.full_name)
            qs = qs.filter(user=person)
        for name, field, choices in (("filter", "transaction_code", CODES), ("source", "source", Log.Source.choices),
                                     ("filter2", "direction", Log.Direction.choices)):
            key = params.get(name)
            if key in dict(choices):
                qs = qs.filter(**{field: key})
                chips.append(dict(choices)[key])
        if params.get("reference_type"):
            qs = qs.filter(reference_type=params["reference_type"])
            chips.append(params["reference_type"])
        if params.get("is_reversed") in ("0", "1"):
            reversed_log = params["is_reversed"] == "1"
            chips.append("برگشت‌خورده" if reversed_log else "بدون برگشت")
            qs = qs.filter(is_reversed=reversed_log)
        start = None
        for name, op, title in (("filterDateStart", "gte", "از "), ("filterDateEnd", "lte", "تا ")):
            if params.get(name):
                try:
                    day = parse_date(params[name])
                except (ValueError, OverflowError):
                    raise ValueError("تاریخ معتبر وارد کنید.") from None
                if start and day < start:
                    raise ValueError("تاریخ پایان پیش از تاریخ شروع است.")
                start = day
                chips.append(title + params[name])
                qs = qs.filter(**{"created_at__date__" + op: day})
        qs = bounds(qs, params, "amount", "amount", chips)
    else:
        qs = ScoreRule.objects.all()
        if text:
            qs = qs.filter(Q(code__icontains=text) | Q(metadata__icontains=text)
                           | Q(code__in=[k for k, label in CODES if text in label]))
        if params.get("filter") in ScoreRule.CalcType.values:
            qs = qs.filter(calc_type=params["filter"])
            chips.append(dict(ScoreRule.CalcType.choices)[params["filter"]])
        if params.get("is_active") in ("0","1"):
            active = params["is_active"] == "1"
            qs = qs.filter(is_active=active)
            chips.append("فعال" if active else "غیرفعال")
    sort = SORT[kind]
    selected = sort.get(params.get("sort"), next(iter(sort.values())))
    return qs.order_by(selected[1], "pk" if kind == "rule" else "-pk"), chips, tab


def category(log):
    if log.transaction_code in ("ADMIN_ADJUST", "ORDER_REFUND") or log.reverses_log_id:
        return "adjust"
    return log.direction


def describe(rule):
    if rule.code == "PROFILE_BIRTH_DATE":
        return "خودکار، یک بار برای عضو", str(rule.default_amount)
    if rule.code in ("INVOICE", "PROJECT"):
        return "دستی هنگام تأیید", "به تشخیص مدیر"
    if rule.code == "PROJECT_PARTICIPATION":
        return "متناسب با سهم همکار", "درصد مشارکت"
    if rule.code == "SURVEY":
        from applications.review.services import POINTS_PER_QUESTION
        return "به ازای هر پاسخ نظرسنجی", str(POINTS_PER_QUESTION)
    label = "پس از انتشار" if rule.code == "GALLERY_PUBLISH" else rule.get_calc_type_display()
    if rule.requires_approval and rule.code != "GALLERY_PUBLISH":
        label += " پس از تأیید"
    if rule.cap_period:
        label += " · " + rule.get_cap_period_display()
    amount = str(rule.default_amount)
    if rule.calc_type == "percent":
        amount += "٪"
    elif rule.calc_type in ("random", "per_level"):
        amount = "متغیر"
    return label, amount


def listing(request, kind):
    params = request.GET
    if kind == "log" and "lookup" in params:
        term = digits(params["lookup"].strip())[:80]
        users = search(members(), term).order_by("pk")[:20] if len(term) >= 2 else ()
        return JsonResponse({"matches": [{"id": u.pk, "title": f"{u.full_name} · {u.referral_code or u.mobile}"}
                                        for u in users]}, headers={"Cache-Control": "private, no-store"})
    msg = ""
    try:
        qs, chips, tab = report(params, kind)
    except ValueError as exc:
        qs, chips, tab, msg = [], [], params.get("tab", "all"), str(exc)
    sizes = (10, 20, 30, 50)
    size = next((n for n in sizes if params.get("count") == str(n)), 50 if kind == "rule" else 10)
    page = Paginator(qs, size).get_page(params.get("page"))
    for row in page:
        if kind == "log":
            row.category = category(row)
        elif kind == "rule":
            row.method, row.amount_label = describe(row)
    missing = []
    if kind == "rule" and not params.get("q") and not chips:
        configured = set(ScoreRule.objects.values_list("code", flat=True))
        missing = [(code, label) for code, label in CODES if code in ("QA_QUESTION", "QA_ANSWER") and code not in configured]
    return render(request, "pages/score/" + {"log":"all_logs", "user_score":"all_user_scores","rule":"all_rules"}[kind] + ".html", dict(
        kind=kind, title=TITLES[kind], page=page, params=params, error=msg, chips=chips, tabs=TABS, tab=tab,
        sizes=sizes, sorts=[(key, val[0]) for key, val in SORT[kind].items()], codes=CODES, sources=Log.Source.choices,
        missing=missing, methods=ScoreRule.CalcType.choices, export_url=reverse("app_score:" + kind + "_export"),
        index=reverse("app_score:" + kind + "_index"),
    ))


def values(row, kind):
    if kind == "user_score":
        return [row.pk, row.full_name, row.referral_code, row.mobile, row.earned, row.spent,
                row.balance, row.level_info["current_level_display"]]
    if kind == "log":
        return [row.pk, jalali(row.created_at), timezone.localtime(row.created_at).strftime("%H:%M:%S"),
                row.user.full_name, row.user.mobile, row.user.referral_code, dict(TABS)[category(row)],
                row.get_transaction_code_display(), row.reason, row.amount if row.direction == "earned" else -row.amount,
                row.balance_after, row.balance_before, row.created_by.full_name if row.created_by else row.get_source_display(),
                row.reference_type, row.reference_id, row.is_reversed]
    return [row.get_code_display(), row.code, *describe(row), "فعال" if row.is_active else "غیرفعال", row.priority,
            row.get_cap_period_display(), row.cap_count, row.max_amount_per_period, row.requires_reference,
            row.requires_approval, jalali(row.valid_from), jalali(row.valid_until), row.pk,
            row.get_calc_type_display(), row.default_amount]


def export(request, kind):
    try:
        qs, _, _ = report(request.GET, kind)
    except ValueError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain; charset=utf-8")
    book = Workbook(write_only=True)
    sheet = book.create_sheet(TITLES[kind])
    sheet.sheet_view.rightToLeft = True
    header = []
    for col, label in enumerate(HEADERS[kind], 1):
        sheet.column_dimensions[get_column_letter(col)].width = 26
        cell = WriteOnlyCell(sheet, value=label)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="066E86")
        header.append(cell)
    sheet.append(header)
    for obj in qs.iterator(chunk_size=1000):
        cells = [WriteOnlyCell(sheet, value=value) for value in values(obj, kind)]
        for cell in cells:
            if cell.data_type == "f":
                cell.data_type = "s"
        sheet.append(cells)
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{kind}-{timezone.localdate()}.xlsx"'
    book.save(response)
    return response
