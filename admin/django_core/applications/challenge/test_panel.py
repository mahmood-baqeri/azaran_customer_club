from datetime import date, timedelta
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings

from applications.score.models import ScoreRule
from .models import Challenge
from .panel import save_puzzles, set_cycle
from .services import available_challenges


class ChallengePanelTests(TestCase):
    def setUp(self):
        ScoreRule.objects.create(code="SIGNUP", default_amount=0)
        self.user = get_user_model().objects.create(username="cycle-test")
        self.rf = RequestFactory()

    def test_saturday_rotation_skips_disabled_and_is_optional(self):
        plan = Challenge.objects.get(weekday=1)
        plan.enabled = True
        plan.save()
        for i in [1, 2]:
            last = Challenge.objects.create(weekday=1, game="quiz", is_day_plan=False,
                title=str(i), config=plan.config, enabled=i == 2, position=i)
        saturday = date(2026, 12, 5)

        def selected(days):
            return available_challenges(self.user, saturday + timedelta(days=days)).get(weekday=1)

        with patch("applications.challenge.panel.day_for", return_value=saturday):
            set_cycle(plan, self.rf.post("/", {"mode": "weekly"}))
        self.assertEqual(selected(6), plan)
        self.assertEqual(selected(7), last)
        self.assertEqual(selected(14), plan)
        set_cycle(plan, self.rf.post("/", {"mode": "personal"}))
        personal = available_challenges(self.user, saturday + timedelta(days=7)).filter(weekday=1)
        self.assertEqual(list(personal), [plan, last])

    def test_puzzle_batch_validates_all_files_before_save(self):
        plan = Challenge.objects.get(weekday=5)
        buf = BytesIO()
        Image.new("RGB", (8, 8)).save(buf, "PNG")

        def upload():
            return SimpleUploadedFile("product.png", buf.getvalue(), content_type="image/png")

        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media, MEDIA_URL="/media/"):
            with self.assertRaises(ValueError):
                save_puzzles(plan, self.rf.post("/", {"images": [upload(), SimpleUploadedFile("bad.png", b"x")]}))
            self.assertEqual(Challenge.objects.filter(weekday=5).count(), 1)
            save_puzzles(plan, self.rf.post("/", {"images": [upload(), upload()]}))
            self.assertEqual(Challenge.objects.filter(weekday=5, enabled=True).count(), 2)
