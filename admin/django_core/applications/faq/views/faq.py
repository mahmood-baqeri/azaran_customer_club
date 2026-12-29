from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg
from applications.score.services import ScoreError
from ..clean_data import answer__clean__data
from ..models import Answer, Category, FAQ
from ..panel import PENDING, decide, eligible, listing, points, workbook
from ..repositories import answer__store, remove


def _index(request, model, export=False):
    RequiredAccess(request, "FaqRead")
    answers = model is Answer
    try:
        rows, counts = listing(model, request.GET, export=export)
    except ValueError as exc:
        response_msg(request, messages.ERROR, str(exc))
        return redirect("app_faq:answer_index" if answers else "app_faq:faq_index")
    if export:
        return workbook(rows, answers)
    count = request.GET.get("count", "")
    size = int(count) if count.isdecimal() and len(count) <= 3 else 20
    page = Paginator(rows, max(1, min(size, 100))).get_page(request.GET.get("page"))
    return render(request, "pages/faq/all_faqs.html", {
        "page": page, "answers": answers, "counts": counts, "points": points(model),
        "categories": Category.objects.order_by("title"),
        "questions_due": FAQ.objects.filter(PENDING).count(),
        "answers_due": Answer.objects.filter(PENDING).count(),
    })


@is_admin_required
def faq_index(request):
    return _index(request, FAQ)


@is_admin_required
def answer_index(request):
    return _index(request, Answer)


@is_admin_required
def faq_export(request):
    return _index(request, FAQ, export=True)


@is_admin_required
def answer_export(request):
    return _index(request, Answer, export=True)


def _detail(request, model, pk):
    RequiredAccess(request, "FaqRead")
    answers = model is Answer
    item = get_object_or_404(model.objects.select_related("user", "reviewed_by",
                             "faq__user" if answers else "category"), pk=pk)
    return render(request, "pages/faq/faq_detail.html", {
        "item": item, "answers": answers, "label": "پاسخ" if answers else "سؤال",
        "points": points(model) if eligible(item.user) else 0,
        "replies": [] if answers else item.answers.select_related("user").order_by("created_at"),
    })


@is_admin_required
def faq_detail(request, id):
    return _detail(request, FAQ, id)


@is_admin_required
def answer_detail(request, answer_id):
    return _detail(request, Answer, answer_id)


def _review(request, model, pk):
    RequiredAccess(request, "FaqUpdate")
    try:
        message = decide(model, pk, request.user, request.POST.get("action"),
                         request.POST.get("reason", "").strip())
    except (ValueError, ScoreError) as exc:
        response_msg(request, messages.ERROR, str(exc))
    except IntegrityError:
        response_msg(request, messages.ERROR, "ثبت انجام نشد. سابقهٔ امتیاز و وضعیت را بررسی کنید.")
    else:
        response_msg(request, messages.SUCCESS, message)
    return redirect("app_faq:answer_index" if model is Answer else "app_faq:faq_index")


@is_admin_required
@require_POST
def faq_toggle_active(request, id):
    return _review(request, FAQ, id)


@is_admin_required
@require_POST
def answer_toggle_active(request, answer_id):
    return _review(request, Answer, answer_id)


@is_admin_required
@require_POST
def faq_delete(request, id):
    RequiredAccess(request, "FaqDelete")
    remove(FAQ, id)
    response_msg(request, messages.SUCCESS, "سؤال و پاسخ‌های آن حذف شدند. امتیازهای قبلی محفوظ‌اند.")
    return redirect("app_faq:faq_index")


@is_admin_required
@require_POST
def answer_delete(request, answer_id):
    RequiredAccess(request, "FaqDelete")
    remove(Answer, answer_id)
    response_msg(request, messages.SUCCESS, "پاسخ حذف شد. امتیازهای قبلی محفوظ‌اند.")
    return redirect("app_faq:answer_index")


@is_admin_required
def answer_create(request, id):
    RequiredAccess(request, "FaqUpdate")
    faq = get_object_or_404(FAQ, pk=id)
    errors = []
    if request.method == "POST":
        cleaned, errors = answer__clean__data(request.POST)
        if not errors:
            try:
                answer__store(cleaned, faq.id, request.user)
            except ValueError as exc:
                errors.append(str(exc))
            else:
                response_msg(request, messages.SUCCESS, "پاسخ مدیر ثبت شد.")
                return redirect("app_faq:faq_detail", id=id)
    return render(request, "pages/faq/answer_editor.html", {"faq": faq, "errors": errors})
