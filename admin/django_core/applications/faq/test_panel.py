from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from applications.score.models import UserScore, UserScoreLog
from applications.score.services import ScoreError
from .models import FAQ, Category, Answer
from .panel import decide, listing
from .repositories import remove


class ModerationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.member, self.manager = User.objects.bulk_create([
            User(username="author", mobile="09120000001", nature="seller", referral_code="TESTQA1"),
            User(username="reviewer", mobile="09120000002", nature="manager", is_staff=True, referral_code="TESTQA2"),
        ])
        self.question = FAQ.objects.create(category=Category.objects.create(title="نصب"),
                                           user=self.member, question="پرسش نمونه")
        self.answer = Answer.objects.create(faq=self.question, user=self.member, answer="پاسخ نمونه")

    def approve(self, row):
        decide(type(row), row.pk, self.manager, "approve", "")

    def test_one_award_per_publication_preserved_after_delete(self):
        with self.assertRaises(ValueError):
            self.approve(self.answer)
        for row in (self.question, self.answer):
            self.approve(row)
            with self.assertRaises(ValueError):
                self.approve(row)
        remove(FAQ, self.question.pk)
        self.assertFalse(Answer.objects.exists())
        self.assertEqual(UserScore.objects.get(user=self.member).current_balance, 3)
        self.assertEqual(UserScoreLog.objects.filter(user=self.member).count(), 2)

    def test_reason_and_status_filters(self):
        with self.assertRaises(ValueError):
            decide(FAQ, self.question.pk, self.manager, "reject", "")
        decide(FAQ, self.question.pk, self.manager, "reject", "متن نامرتبط")
        rows, counts = listing(FAQ, {"state": "rejected"})
        self.assertEqual(rows.get().rejection_reason, "متن نامرتبط")
        self.assertEqual((counts["pending"], counts["rejected"]), (0, 1))
        self.assertFalse(UserScoreLog.objects.filter(user=self.member).exists())

    def test_failed_award_rolls_back_publication(self):
        with patch("applications.faq.panel.record_score_transaction", side_effect=ScoreError("خطا")):
            with self.assertRaises(ScoreError):
                self.approve(self.question)
        self.question.refresh_from_db()
        self.assertEqual(self.question.state, "pending")
        self.assertIsNone(self.question.reviewed_at)

    def test_staff_reply_does_not_earn_points(self):
        self.approve(self.question)
        self.answer.user = self.manager
        self.answer.save()
        self.approve(self.answer)
        self.assertFalse(UserScoreLog.objects.filter(user=self.manager).exists())
