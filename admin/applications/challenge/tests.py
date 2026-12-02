from io import BytesIO
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from PIL import Image

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from applications.score.models import ScoreRule, UserScore, UserScoreLog

from .models import Attempt, Challenge, Progress
from .services import action, day_for, status


class WeeklyChallengesTests(TestCase):
    def setUp(self):
        ScoreRule.objects.create(code="SIGNUP", default_amount=0)
        self.user = get_user_model().objects.create(username="weekly-test")
        self.start = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        Challenge.objects.update(enabled=True)

    def test_all_seven_games_and_unique_bonus(self):
        daily_points = 0
        for offset in range(7):
            now = self.start + timedelta(days=offset)
            day = day_for(now)
            with patch("applications.challenge.services.timezone.now", return_value=now):
                action(self.user, day, "start", None)
                before = status(self.user)["today"]
                self.assertNotIn("correct", before["game_data"])
                self.assertNotIn("target", before["game_data"])
                attempt = Attempt.objects.get(user=self.user, day=day)
                values = {
                    "wheel": None, "quiz": attempt.snapshot["config"].get("correct"),
                    "box": 0, "treasure": attempt.state.get("target"),
                    "puzzle": list(range(6)), "attendance": None,
                }
                action(self.user, day, "play", values[attempt.game])
                action(self.user, day, "play", values[attempt.game])
                response = status(self.user)
                self.assertEqual(response["streak"], offset + 1)
                self.assertEqual(response["today"]["result"]["weekly_bonus"], 20 if offset == 6 else 0)
                daily_points += response["today"]["result"]["points"]
                if offset == 6:
                    self.assertEqual(response["today"]["result"]["weekly_total"], daily_points + 20)
                    self.assertEqual(response["today"]["attendance"], 1)
        logs = UserScoreLog.objects.filter(user=self.user, transaction_code="WEEKLY_CHALLENGE")
        self.assertEqual(logs.filter(reference_type="challenge_week").count(), 1)
        self.assertEqual(UserScore.objects.get(user=self.user).current_balance, sum(log.amount for log in logs))

    def test_missed_day_restarts_and_stale_submission_is_rejected(self):
        Progress.objects.create(user=self.user, last_day=day_for(self.start), streak=4)
        later = self.start + timedelta(days=2)
        with patch("applications.challenge.services.timezone.now", return_value=later):
            self.assertEqual(status(self.user)["streak"], 0)
            with self.assertRaises(ValueError):
                action(self.user, day_for(self.start), "start", None)
            action(self.user, day_for(later), "start", None)
            action(self.user, day_for(later), "play", 0)
            self.assertEqual(status(self.user)["streak"], 1)

    def test_puzzle_deadline_and_snapshot(self):
        now = self.start + timedelta(days=5)
        day = day_for(now)
        with patch("applications.challenge.services.timezone.now", return_value=now):
            action(self.user, day, "start", None)
            Challenge.objects.filter(weekday=5).update(enabled=False, reward=99)
            self.assertEqual(status(self.user)["today"]["game"], "puzzle")
        with patch("applications.challenge.services.timezone.now", return_value=now + timedelta(seconds=61)):
            action(self.user, day, "play", list(range(6)))
            self.assertEqual(status(self.user)["today"]["result"]["points"], 0)
@override_settings(MIDDLEWARE=[
    middleware for middleware in settings.MIDDLEWARE
    if middleware != "applications.log.middleware.RequestLogMiddleware"
])
class ChallengeManagerTests(TestCase):
    def setUp(self):
        ScoreRule.objects.create(code="SIGNUP", default_amount=0)
        self.manager = get_user_model().objects.create_superuser(
            username="challenge-manager", email="manager@example.test", password="test-password",
        )
        self.client = Client()

    def test_manager_pages_are_protected_and_render(self):
        url = reverse("app_challenge:index")
        self.assertEqual(self.client.get(url, secure=True).status_code, 302)
        self.client.force_login(self.manager)
        challenge = Challenge.objects.first()
        for name, kwargs in [
            ("index", {}), ("create", {}), ("edit", {"pk": challenge.pk}),
            ("reward", {}), ("attempts", {}),
        ]:
            response = self.client.get(reverse(f"app_challenge:{name}", kwargs=kwargs), secure=True)
            self.assertEqual(response.status_code, 200, name)

    def test_publish_requires_valid_game_settings(self):
        self.client.force_login(self.manager)
        challenge = Challenge.objects.get(weekday=1)
        url = reverse("app_challenge:edit", kwargs={"pk": challenge.pk})
        fields = {"weekday": 1, "game": "quiz", "title": challenge.title, "reward": 1, "enabled": "on"}
        response = self.client.post(url, fields, secure=True)
        self.assertContains(response, "متن سؤال لازم است")
        challenge.refresh_from_db()
        self.assertFalse(challenge.enabled)

        response = self.client.post(url, {
            **fields, "question": "متن سؤال", "option_0": "الف", "option_2": "ب", "correct": 3,
        }, secure=True)
        self.assertEqual(response.status_code, 302)
        challenge.refresh_from_db()
        self.assertTrue(challenge.enabled)
        self.assertEqual(challenge.config, {"question": "متن سؤال", "options": ["الف", "ب"], "correct": 1})

    def test_upload_and_keep_puzzle_image(self):
        self.client.force_login(self.manager)
        challenge = Challenge.objects.get(weekday=5)
        url = reverse("app_challenge:edit", kwargs={"pk": challenge.pk})
        fields = {"weekday": 5, "game": "puzzle", "title": challenge.title, "reward": 1, "seconds": 45}
        buffer = BytesIO()
        Image.new("RGB", (8, 8)).save(buffer, format="PNG")
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media, MEDIA_URL="/media/"):
            upload = SimpleUploadedFile("puzzle.png", buffer.getvalue(), content_type="image/png")
            self.assertEqual(self.client.post(url, {**fields, "puzzle_upload": upload}, secure=True).status_code, 302)
            challenge.refresh_from_db()
            image = challenge.config["image"]
            self.assertTrue(default_storage.exists(image.removeprefix("/media/")))
            response = self.client.post(url, {**fields, "puzzle_url": image}, secure=True)
            self.assertEqual(response.status_code, 302)
            challenge.refresh_from_db()
            self.assertEqual(challenge.config["image"], image)

    def test_duplicate_day_and_invalid_reward_show_errors(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("app_challenge:create"), {
            "weekday": 1, "game": "attendance", "title": "چالش تکراری", "reward": 1,
        }, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("weekday", response.context["form"].errors)
        response = self.client.post(reverse("app_challenge:reward"), {"points": -1}, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("points", response.context["form"].errors)
