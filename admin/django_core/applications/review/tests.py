from datetime import datetime, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from applications.score.models import ScoreRule, UserScore, UserScoreLog
from .models import ReviewTopic, ReviewQuestion, ReviewSubmission, ReviewAnswer
from .services import submit_survey, survey_state, week_start
from .views.topics import TopicForm, QuestionForm
from django.template.loader import get_template


class SurveyTests(TestCase):
    def setUp(self):
        ReviewTopic.objects.update(is_active=False)
        ScoreRule.objects.create(code="SIGNUP", default_amount=0)
        self.user = get_user_model().objects.create(username="survey-test")
        self.topic = ReviewTopic.objects.create(title="اول", position=0)
        self.q = ReviewQuestion.objects.create(topic=self.topic, question="کیفیت؟")
        self.second = ReviewTopic.objects.create(title="دوم", position=1)
        self.q2 = ReviewQuestion.objects.create(topic=self.second, question="بسته‌بندی؟")
        self.now = datetime(2026, 12, 4, 18, tzinfo=dt_timezone.utc)

    def test_tehran_saturday_boundary(self):
        self.assertEqual(str(week_start(datetime(2026, 12, 4, 20, 29, tzinfo=dt_timezone.utc))), "2026-11-28")
        self.assertEqual(str(week_start(datetime(2026, 12, 4, 20, 30, tzinfo=dt_timezone.utc))), "2026-12-05")

    def test_admin_forms_and_templates(self):
        self.assertIn("feedback_labels", TopicForm().fields)
        form = QuestionForm({"question": "انتخاب؟", "kind": "choice", "position": 2,
                             "is_active": "on", "option_lines": "بله\nخیر"}, topic=self.topic)
        self.assertTrue(form.is_valid(), form.errors)
        question = form.save()
        self.assertEqual(question.options, ["بله", "خیر"])
        invalid = QuestionForm({"question": "انتخاب؟", "kind": "choice", "position": 3,
                               "option_lines": "فقط یک گزینه"}, topic=self.topic)
        self.assertFalse(invalid.is_valid())
        for name in ("topics", "topic_edit", "answer_note", "all_answers"):
            get_template(f"pages/review/{name}.html")

    @patch("applications.review.services.timezone.now")
    def test_weekly_order_validation_and_single_reward(self, now):
        now.return_value = self.now
        self.assertEqual(survey_state(self.user.pk)["current"], self.topic.pk)
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.second.pk, [{"question_id": self.q2.pk, "answer": "average"}])
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.topic.pk, [{"question_id": self.q.pk, "answer": "little"}])
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.topic.pk, [])
        result = submit_survey(self.user.pk, self.topic.pk, [
            {"question_id": self.q.pk, "answer": "little", "explanation": "توضیح"}])
        self.assertEqual(result["points"], 2)
        self.assertEqual(UserScore.objects.get(user=self.user).current_balance, 2)
        self.assertFalse(survey_state(self.user.pk)["available"])
        self.assertEqual(survey_state(self.user.pk)["last_completed_title"], self.topic.title)
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.topic.pk, [{"question_id": self.q.pk, "answer": "average"}])
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.second.pk, [{"question_id": self.q2.pk, "answer": "average"}])
        now.return_value = datetime(2026, 12, 11, 18, tzinfo=dt_timezone.utc)
        self.assertEqual(survey_state(self.user.pk)["current"], self.second.pk)
        submit_survey(self.user.pk, self.second.pk, [{"question_id": self.q2.pk, "answer": "unknown"}])
        self.assertEqual(ReviewSubmission.objects.filter(user=self.user).count(), 2)
        self.assertEqual(ReviewAnswer.objects.filter(user=self.user).count(), 2)
        self.assertEqual(UserScore.objects.get(user=self.user).current_balance, 4)
        self.assertEqual(UserScoreLog.objects.filter(user=self.user, transaction_code="SURVEY").count(), 2)

    @patch("applications.review.services.timezone.now")
    def test_conditional_and_duplicate_answers(self, now):
        now.return_value = self.now
        parent = ReviewQuestion.objects.create(topic=self.topic, question="ثبت؟", kind="choice",
                                                options=["بله", "خیر"], position=1)
        child = ReviewQuestion.objects.create(topic=self.topic, question="چرا؟", kind="choice",
                    options=["دلیل اول", "دلیل دوم"], position=2, depends_on=parent, condition_value="1")
        answers = [{"question_id": self.q.pk, "answer": "average"},
                   {"question_id": parent.pk, "answer": "1"}]
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.topic.pk, answers)
        answers.append({"question_id": child.pk, "answer": "0"})
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.topic.pk, answers + [answers[0]])
        self.assertEqual(submit_survey(self.user.pk, self.topic.pk, answers)["points"], 6)

    @patch("applications.review.services.timezone.now")
    def test_schedule_is_frozen_on_submission(self, now):
        from datetime import timedelta
        from .models import SurveySchedule
        now.return_value = self.now + timedelta(days=1)
        schedule = SurveySchedule.objects.create(pk=1, delay_days=1)
        submit_survey(self.user.pk, self.topic.pk, [{"question_id": self.q.pk, "answer": "average"}])
        schedule.delay_days = 7
        schedule.save()
        now.return_value += timedelta(hours=23)
        self.assertFalse(survey_state(self.user.pk)["available"])
        other = [{"question_id": self.q2.pk, "answer": "average"}]
        with self.assertRaises(ValueError):
            submit_survey(self.user.pk, self.second.pk, other)
        now.return_value += timedelta(hours=1)
        self.assertTrue(survey_state(self.user.pk)["available"])
        submit_survey(self.user.pk, self.second.pk, other)
        self.assertIsNone(survey_state(self.user.pk)["current"])
