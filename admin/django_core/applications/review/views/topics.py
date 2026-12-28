from django import forms
from django.contrib import messages
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from ..models import ReviewTopic, ReviewQuestion, ReviewAnswer


class TopicForm(forms.ModelForm):
    feedback_labels = forms.CharField(label="دیدگاه‌های تکمیلی اختیاری (هر خط یک عنوان)", required=False,
                                      widget=forms.Textarea(attrs={"rows": 3}))

    class Meta:
        model = ReviewTopic
        fields = ["title", "image", "position", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["image"].required = True
        if not self.is_bound:
            self.fields["feedback_labels"].initial = "\n".join(self.instance.feedback_fields or [])

    def clean_feedback_labels(self):
        labels = [s.strip() for s in self.cleaned_data["feedback_labels"].splitlines() if s.strip()]
        if len(labels) > 10 or any(len(s) > 150 for s in labels):
            raise forms.ValidationError("حداکثر ۱۰ عنوان، هر کدام تا ۱۵۰ نویسه وارد کنید.")
        return labels

    def save(self, commit=True):
        self.instance.feedback_fields = self.cleaned_data["feedback_labels"]
        return super().save(commit=commit)


class QuestionForm(forms.ModelForm):
    option_lines = forms.CharField(label="گزینه‌ها (هر گزینه در یک خط)", required=False,
                                   widget=forms.Textarea(attrs={"rows": 4}))

    class Meta:
        model = ReviewQuestion
        fields = ["question", "kind", "position", "is_active", "depends_on", "condition_value"]

    def __init__(self, *args, topic, **kwargs):
        super().__init__(*args, **kwargs)
        self.topic = topic
        self.instance.topic = topic
        self.fields["depends_on"].queryset = topic.questions.filter(kind="choice").exclude(pk=self.instance.pk)
        if not self.is_bound:
            self.fields["option_lines"].initial = "\n".join(self.instance.options or [])

    def clean(self):
        data = super().clean()
        lines = [s.strip() for s in (data.get("option_lines") or "").splitlines() if s.strip()]
        if data.get("kind") == "choice" and (len(lines) < 2 or len(set(lines)) != len(lines)
                or any(len(s) > 500 for s in lines)):
            self.add_error("option_lines", "حداقل دو گزینه متفاوت و معتبر وارد کنید.")
        if data.get("kind") != "choice":
            lines = []
        parent = data.get("depends_on")
        value = data.get("condition_value") or ""
        if parent:
            if not value.isdigit() or int(value) >= len(parent.options or []):
                self.add_error("condition_value", "شماره گزینه سؤال شرطی را از صفر وارد کنید.")
            if (parent.position, parent.pk) >= (data.get("position", 0), self.instance.pk or 10**18) or parent.depends_on_id:
                self.add_error("depends_on", "سؤال شرطی باید یک سؤال چندگزینه‌ای مستقل و زودتر باشد.")
        elif value:
            self.add_error("condition_value", "ابتدا سؤال شرطی را انتخاب کنید.")
        if self.instance.pk and self.instance.dependent_questions.exists():
            if data.get("kind") != "choice" or parent or any(
                (data.get("position", 0), self.instance.pk) >= (d.position, d.pk)
                or not d.condition_value.isdigit() or int(d.condition_value) >= len(lines)
                for d in self.instance.dependent_questions.all()
            ):
                self.add_error("kind", "ترتیب و گزینه‌های سؤال وابسته را ابتدا اصلاح کنید.")
        self.instance.options = lines
        return data


@is_admin_required
def topic_index(request):
    RequiredAccess(request, "ReviewRead")
    topics = ReviewTopic.objects.annotate(question_count=Count("questions", distinct=True),
                                          submission_count=Count("submissions", distinct=True))
    return render(request, "pages/review/topics.html", {"topics": topics})


@is_admin_required
@require_http_methods(["GET", "POST"])
def topic_edit(request, id=None):
    RequiredAccess(request, "ReviewUpdate" if id else "ReviewCreate")
    item = get_object_or_404(ReviewTopic, pk=id) if id else ReviewTopic()
    form = TopicForm(request.POST or None, request.FILES or None, instance=item)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            if id:
                ReviewTopic.objects.select_for_update().get(pk=id)
            form.save()
        messages.success(request, "موضوع ذخیره شد.")
        return redirect("app_review:topic_edit", id=item.pk)
    return render(request, "pages/review/topic_edit.html", {
        "form": form, "topic": item, "questions": item.questions.all() if item.pk else []})


@is_admin_required
@require_http_methods(["GET", "POST"])
def question_edit(request, topic_id, id=None):
    RequiredAccess(request, "ReviewUpdate" if id else "ReviewCreate")
    topic = get_object_or_404(ReviewTopic, pk=topic_id)
    item = get_object_or_404(ReviewQuestion, pk=id, topic=topic) if id else ReviewQuestion(topic=topic)
    form = QuestionForm(request.POST or None, instance=item, topic=topic)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            ReviewTopic.objects.select_for_update().get(pk=topic.pk)
            form.save()
        messages.success(request, "سؤال ذخیره شد.")
        return redirect("app_review:topic_edit", id=topic.pk)
    return render(request, "pages/review/topic_edit.html", {"form": form, "topic": topic, "editing_question": True})


@is_admin_required
@require_POST
def question_switch(request, topic_id, id):
    RequiredAccess(request, "ReviewUpdate")
    with transaction.atomic():
        get_object_or_404(ReviewTopic.objects.select_for_update(), pk=topic_id)
        item = get_object_or_404(ReviewQuestion, pk=id, topic_id=topic_id)
        item.is_active = not item.is_active
        item.save(update_fields=["is_active", "updated_at"])
    return redirect("app_review:topic_edit", id=topic_id)


@is_admin_required
def legacy_create(request):
    RequiredAccess(request, "ReviewCreate")
    return redirect("app_review:topic_index")


@is_admin_required
def legacy_update(request, id):
    RequiredAccess(request, "ReviewUpdate")
    item = get_object_or_404(ReviewQuestion, pk=id)
    if item.topic_id:
        return redirect("app_review:question_topic_edit", topic_id=item.topic_id, id=id)
    from .review_question import question_update
    return question_update(request, id)


class AnswerNoteForm(forms.ModelForm):
    class Meta:
        model = ReviewAnswer
        fields = ["admin_note"]
        widgets = {"admin_note": forms.Textarea(attrs={"rows": 4})}


@is_admin_required
@require_http_methods(["GET", "POST"])
def answer_note(request, id):
    RequiredAccess(request, "ReviewUpdate" if request.method == "POST" else "ReviewRead")
    answer = get_object_or_404(ReviewAnswer.objects.select_related("user", "question", "submission"), pk=id)
    form = AnswerNoteForm(request.POST if request.method == "POST" else None, instance=answer)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "یادداشت مدیر ذخیره شد.")
        return redirect("app_review:answer_index")
    return render(request, "pages/review/answer_note.html", {"answer": answer, "form": form})
