from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from applications.score.models import UserScore, UserScoreLog
from applications.user.models import User
from .models import ReviewTopic, ReviewQuestion, ReviewSubmission, ReviewAnswer, SurveySchedule

TEHRAN = ZoneInfo("Asia/Tehran")
POINTS_PER_QUESTION = 2
RATINGS = dict(ReviewAnswer.AnswerItem.choices)
NEGATIVE = {"very_little", "little"}


def week_start(now=None):
    day = (now or timezone.now()).astimezone(TEHRAN).date()
    return day - timedelta(days=(day.weekday() - 5) % 7)


def next_saturday(week):
    return datetime.combine(week + timedelta(days=7), time.min, tzinfo=TEHRAN)


def published_topics():
    return ReviewTopic.objects.filter(is_active=True, questions__is_active=True).distinct().order_by("position", "pk")


def question_data(q):
    options = RATINGS if q.kind == ReviewQuestion.Kind.RATING else dict(enumerate(q.options))
    return {"id": q.pk, "question": q.question, "kind": q.kind,
            "options": [{"value": str(k), "label": v} for k, v in options.items()],
            "depends_on": q.depends_on_id, "condition_value": q.condition_value}


def unlock_at(row):
    if row.delay_days is None:
        return next_saturday(row.week_start)
    return row.created_at + timedelta(days=row.delay_days)


def survey_state(user_id):
    topics = list(published_topics())
    submissions = list(ReviewSubmission.objects.filter(user_id=user_id)
                       .order_by("-created_at", "-pk").only("topic_id", "topic_title", "created_at", "delay_days", "week_start"))
    completed = {row.topic_id for row in submissions}
    current = next((t for t in topics if t.pk not in completed), None)
    unlock = unlock_at(submissions[0]) if submissions else None
    available = bool(current and (not unlock or timezone.now() >= unlock))
    questions = list(current.questions.filter(is_active=True).order_by("position", "pk")) if available else []
    return {
        "topics": [{"id": t.pk, "title": t.title, "image": t.image.url if t.image else None,
                    "done": t.pk in completed} for t in topics],
        "current": current.pk if current else None, "available": available,
        "last_completed_title": submissions[0].topic_title if submissions else None,
        "next_available_at": unlock.isoformat() if current and not available else None,
        "points_per_question": POINTS_PER_QUESTION,
        "feedback_fields": current.feedback_fields if available else [],
        "questions": [question_data(q) for q in questions],
    }


def visible_questions(questions, answers):
    # Dependencies are restricted to earlier choice questions in the admin form.
    visible = []
    visible_ids = set()
    for q in questions:
        if q.depends_on_id and (q.depends_on_id not in visible_ids or
                answers.get(q.depends_on_id, {}).get("answer") != q.condition_value):
            continue
        visible.append(q)
        visible_ids.add(q.pk)
    return visible


@transaction.atomic
def submit_survey(user_id, topic_id, items, feedback=None):
    # Serialize submissions for this user, including concurrent requests for different topics.
    User.objects.select_for_update().get(pk=user_id)
    now = timezone.now()
    week = week_start(now)
    last = ReviewSubmission.objects.filter(user_id=user_id).order_by("-created_at", "-pk").first()
    if last and now < unlock_at(last):
        raise ValueError("تا زمان فعال شدن موضوع بعدی امکان ثبت مجدد وجود ندارد.")
    delay = SurveySchedule.objects.filter(pk=1).values_list("delay_days", flat=True).first()
    done = ReviewSubmission.objects.filter(user_id=user_id).values_list("topic_id", flat=True)
    topic = published_topics().exclude(pk__in=done).first()
    if not topic or str(topic.pk) != str(topic_id):
        raise ValueError("این موضوع برای پاسخ‌گویی در دسترس نیست.")
    topic = ReviewTopic.objects.select_for_update().get(pk=topic.pk)
    if not topic.is_active:
        raise ValueError("موضوع غیرفعال است.")
    questions = list(topic.questions.filter(is_active=True).order_by("position", "pk"))
    if not questions or not isinstance(items, list):
        raise ValueError("پاسخ‌های نظرسنجی نامعتبر است.")
    if feedback is None:
        feedback = {}
    if not isinstance(feedback, dict) or any(
        not isinstance(k, str) or not k.isdigit() or int(k) >= len(topic.feedback_fields)
        or not isinstance(v, str) or len(v) > 800 for k, v in feedback.items()
    ):
        raise ValueError("دیدگاه‌های تکمیلی نامعتبر است.")
    answers = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("ساختار پاسخ نامعتبر است.")
        qid = item.get("question_id")
        if type(qid) is not int or qid in answers:
            raise ValueError("شناسه سؤال نامعتبر یا تکراری است.")
        if not isinstance(item.get("answer"), str) or not isinstance(item.get("explanation", ""), str):
            raise ValueError("پاسخ نامعتبر است.")
        answers[qid] = {"answer": item["answer"].strip(), "explanation": item.get("explanation", "").strip()}
    visible = visible_questions(questions, answers)
    if set(answers) != {q.pk for q in visible}:
        raise ValueError("به همه سؤال‌های قابل نمایش پاسخ دهید.")
    rows = []
    for q in visible:
        a = answers[q.pk]
        value, explanation = a["answer"], a["explanation"]
        if q.kind == ReviewQuestion.Kind.RATING:
            labels = RATINGS
        elif q.kind == ReviewQuestion.Kind.CHOICE:
            labels = {str(i): label for i, label in enumerate(q.options)}
        else:
            labels = None
        if not value or len(value) > 500 or len(explanation) > 800 or (labels is not None and value not in labels):
            raise ValueError(f"پاسخ سؤال «{q.question}» معتبر نیست.")
        if q.kind == ReviewQuestion.Kind.RATING and value in NEGATIVE and not explanation:
            raise ValueError(f"توضیح سؤال «{q.question}» برای پاسخ ناراضی الزامی است.")
        rows.append(ReviewAnswer(user_id=user_id, question=q, answer=value,
                                 explanation=explanation, question_text=q.question,
                                 answer_label=labels[value] if labels else value))
    points = len(rows) * POINTS_PER_QUESTION
    saved_feedback = [{"label": topic.feedback_fields[int(k)], "value": v.strip()}
                      for k, v in feedback.items() if v.strip()]
    submission = ReviewSubmission.objects.create(user_id=user_id, topic=topic, week_start=week,
                                                 delay_days=delay, topic_title=topic.title, points=points, feedback=saved_feedback)
    for row in rows:
        row.submission = submission
    ReviewAnswer.objects.bulk_create(rows)
    score, _ = UserScore.objects.select_for_update().get_or_create(user_id=user_id)
    before = score.current_balance
    score.current_balance += points
    score.total_earned += points
    score.save(update_fields=["current_balance", "total_earned", "updated_at"])
    UserScoreLog.objects.create(user_id=user_id, transaction_code=UserScoreLog.TransactionCode.SURVEY,
        direction=UserScoreLog.Direction.EARNED, amount=points, balance_before=before,
        balance_after=score.current_balance, reference_type="review_submission",
        reference_id=str(submission.pk), idempotency_key=f"survey:{submission.pk}",
        source=UserScoreLog.Source.SYSTEM, reason=topic.title)
    return {"points": points, "balance": score.current_balance, "next_available_at": unlock_at(submission).isoformat()}
