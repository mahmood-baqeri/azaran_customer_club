from django.db import transaction
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.db.models.functions import Concat
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell

from applications.score.models import ScoreRule, UserScoreLog
from applications.score.services import record_score_transaction
from applications.user.member_panel import digits, jalali, parse_date
from .models import FAQ, Answer

PENDING = Q(is_active=False, rejection_reason="")
PUBLISHED = Q(is_active=True)
REJECTED = Q(is_active=False) & ~Q(rejection_reason="")
STATES = {"pending": PENDING, "published": PUBLISHED, "rejected": REJECTED}
CODES = {FAQ: "QA_QUESTION", Answer: "QA_ANSWER"}


def points(model):
    rule = ScoreRule.objects.filter(code=CODES[model]).first()
    if not rule or not rule.is_currently_valid():
        return 0
    return rule.default_amount


def eligible(user):
    return user and not user.is_staff and user.nature != "manager"


@transaction.atomic
def decide(model, pk, actor, action, reason):
    item = get_object_or_404(model.objects.select_for_update(), pk=pk)
    if item.state != "pending":
        raise ValueError("این مورد قبلاً بررسی شده است.")
    if action == "reject":
        if not reason or len(reason) > 1000:
            raise ValueError("دلیل رد را در حداکثر ۱۰۰۰ نویسه وارد کنید.")
        item.rejection_reason = reason
        message = "دلیل رد ثبت شد."
    elif action == "approve":
        if model is Answer and not item.faq.is_active:
            raise ValueError("ابتدا باید سؤال مرتبط منتشر شود.")
        item.is_active = True
        message = "منتشر شد."
        if eligible(item.user) and points(model):
            log, created = record_score_transaction(
                user_id=item.user_id, code=CODES[model], reference_type=model._meta.model_name,
                reference_id=str(item.pk), source=UserScoreLog.Source.ADMIN,
                created_by_id=actor.pk, reason=f"تأیید {'سؤال' if model is FAQ else 'پاسخ'} شماره {item.pk}",
            )
            if created:
                message = f"منتشر شد و {log.amount} امتیاز ثبت شد."
    else:
        raise ValueError("عملیات بررسی مشخص نیست.")
    item.reviewed_at = timezone.now()
    item.reviewed_by = actor
    item.save(update_fields=["is_active", "rejection_reason", "reviewed_at", "reviewed_by", "updated_at"])
    return message


def listing(model, params, *, export=False):
    answers = model is Answer
    rows = model.objects.select_related("user", "faq__category" if answers else "category")
    if not answers:
        rows = rows.annotate(
            answers_count=Count("answers"),
            published_count=Count("answers", filter=Q(answers__is_active=True)),
        )
    query = params.get("q", "").strip()
    if query:
        rows = rows.alias(member=Concat("user__first_name", Value(" "), "user__last_name"))
        text = (Q(answer__icontains=query) | Q(faq__question__icontains=query)
                if answers else Q(question__icontains=query))
        cond = text | Q(member__icontains=query) | Q(user__mobile__icontains=digits(query))
        if query.isdecimal() and len(query) < 19:
            cond |= Q(pk=int(query))
        rows = rows.filter(cond)
    category = params.get("category", "")
    if category.isdecimal() and len(category) < 19:
        rows = rows.filter(**{"faq__category_id" if answers else "category_id": int(category)})
    if not answers and params.get("has_answer") in ("0", "1"):
        rows = rows.filter(answers_count__gt=0) if params["has_answer"] == "1" else rows.filter(answers_count=0)
    if params.get("created_from"):
        try:
            rows = rows.filter(created_at__date__gte=parse_date(params["created_from"]))
        except (OverflowError, ValueError):
            raise ValueError("تاریخ شروع معتبر نیست.") from None
    if params.get("is_active") in ("0", "1"):
        rows = rows.filter(is_active=params["is_active"] == "1")
    counts = {} if export else rows.aggregate(total=Count("pk"), **{
        key: Count("pk", filter=condition) for key, condition in STATES.items()
    })
    state = params.get("state", "")
    if state in STATES:
        rows = rows.filter(STATES[state])
    order = {"asc": ["pk"], "desc": ["-pk"]}
    if not answers:
        order.update(answers_desc=["-answers_count", "-pk"], answers_asc=["answers_count", "-pk"])
    priority = Case(When(PENDING, then=0), When(PUBLISHED, then=1), default=2, output_field=IntegerField())
    return rows.order_by(*order.get(params.get("sort"), [priority, "-pk"])), counts


def workbook(rows, answers):
    book = Workbook(write_only=True)
    sheet = book.create_sheet("پرسش از اهل فن")
    sheet.sheet_view.rightToLeft = True
    sheet.append(["شماره", "دسته‌بندی", "عضو", "موبایل", "سؤال",
                  *(["پاسخ"] if answers else ["تعداد پاسخ", "پاسخ منتشرشده"]),
                  "وضعیت", "تاریخ ایجاد", "دلیل رد", "تاریخ بررسی"])
    for row in rows.iterator(chunk_size=500):
        question = row.faq if answers else row
        values = [row.pk, question.category.title, row.user.full_name if row.user else "پشتیبانی",
                  row.user.mobile if row.user else "", question.question,
                  *([row.answer] if answers else [row.answers_count, row.published_count]),
                  row.state_label, jalali(row.created_at), row.rejection_reason, jalali(row.reviewed_at)]
        cells = []
        for value in values:
            cell = WriteOnlyCell(sheet, value=value)
            if isinstance(value, str):
                cell.data_type = "s"
            cells.append(cell)
        sheet.append(cells)
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = 'attachment; filename="answers.xlsx"' if answers else 'attachment; filename="questions.xlsx"'
    book.save(response)
    return response
