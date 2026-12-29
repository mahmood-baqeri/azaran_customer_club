from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.user.models import User
from ..models import ReviewTopic, ReviewSubmission, ReviewAnswer, SurveySchedule
from ..services import survey_state, question_data, POINTS_PER_QUESTION


class ScheduleForm(forms.Form):
    delay_days = forms.IntegerField(required=False, min_value=1, max_value=365,
                                    label="فاصلهٔ فعال‌سازی (روز)")


def draw(request, tab, **context):
    topics = list(ReviewTopic.objects.prefetch_related("questions").order_by("position", "pk"))
    active = []
    for topic in topics:
        topic.live_count = sum(q.is_active for q in topic.questions.all())
        if topic.is_active and topic.live_count:
            active.append(topic)
            topic.number = len(active)
    mobile = request.GET.get("mobile", "").strip()
    member = User.objects.filter(mobile=mobile).first() if mobile else None
    state = survey_state(member.pk) if member else None
    done = {t["id"] for t in state["topics"] if t["done"]} if state else set()
    current_id = state["current"] if state else active[0].pk if active else None
    current = next((t for t in active if t.pk == current_id), None)
    return render(request, "pages/review/" + tab + ".html", dict(
        topics=topics, active=active, live_count=sum(t.live_count for t in active),
        delay=SurveySchedule.objects.filter(pk=1).values_list("delay_days", flat=True).first(),
        points=POINTS_PER_QUESTION, mobile=mobile, member=member, state=state,
        done=done, remaining=len(active)-len(done), current=current, tab=tab, **context))


@is_admin_required
def index(request):
    RequiredAccess(request, "ReviewRead")
    return draw(request, "topics")


@is_admin_required
@require_POST
def move(request, id):
    RequiredAccess(request, "ReviewUpdate")
    with transaction.atomic():
        items = list(ReviewTopic.objects.select_for_update().order_by("position", "pk"))
        pos = next((i for i, t in enumerate(items) if t.pk == id), None)
        step = {"up": -1, "down": 1}.get(request.POST.get("direction"))
        if pos is not None and step and 0 <= pos + step < len(items):
            items[pos], items[pos+step] = items[pos+step], items[pos]
            for i, item in enumerate(items, 1):
                item.position = i
            ReviewTopic.objects.bulk_update(items, ["position"])
    return redirect("app_review:topic_index")


@is_admin_required
@require_http_methods(["GET", "POST"])
def schedule(request):
    RequiredAccess(request, "ReviewUpdate" if request.method == "POST" else "ReviewRead")
    config = SurveySchedule.objects.filter(pk=1).first()
    form = ScheduleForm(request.POST if request.method == "POST" else None,
                        initial={"delay_days": config.delay_days if config else None})
    if form.is_valid():
        SurveySchedule.objects.update_or_create(pk=1, defaults=form.cleaned_data)
        messages.success(request, "زمان‌بندی برای ثبت‌های بعدی ذخیره شد.")
        return redirect("app_review:schedule")
    return draw(request, "schedule", form=form)


@is_admin_required
def preview(request, id):
    RequiredAccess(request, "ReviewRead")
    topic = get_object_or_404(ReviewTopic, pk=id)
    questions = [question_data(q) for q in topic.questions.filter(is_active=True)]
    return render(request, "pages/review/preview.html", {"topic":topic, "questions":questions})


@is_admin_required
def reports(request):
    RequiredAccess(request, "ReviewRead")
    rows = ReviewSubmission.objects.select_related("user").prefetch_related(
        Prefetch("answers", queryset=ReviewAnswer.objects.select_related("question").order_by("pk")))
    q = request.GET.get("q", "").strip()
    if q:
        rows = rows.filter(Q(user__mobile__icontains=q) | Q(user__first_name__icontains=q)
                           | Q(user__last_name__icontains=q) | Q(topic_title__icontains=q))
    if request.GET.get("mobile"):
        rows = rows.filter(user__mobile=request.GET["mobile"].strip())
    page = Paginator(rows.order_by("-created_at", "-pk"), 20).get_page(request.GET.get("page"))
    ratings = dict(zip(("very_little","little","average","a_lot","very_much"), range(1,6)))
    for row in page:
        scores = [ratings[a.answer] for a in row.answers.all()
                  if a.question.kind == "rating" and a.answer in ratings]
        row.mean = round(sum(scores)/len(scores), 1) if scores else None
    return draw(request, "reports", page=page)
