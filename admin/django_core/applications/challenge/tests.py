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

from applications.role.models import Actions, Role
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
                action(self.user, day, "play", values[attempt.game], challenge_id=attempt.challenge_id)
                action(self.user, day, "play", values[attempt.game], challenge_id=attempt.challenge_id)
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

    def test_ordered_unused_items_are_selected_per_user(self):
        original = Challenge.objects.get(weekday=1)
        original.position = 20
        original.save(update_fields=["position"])
        first = Challenge.objects.create(
            weekday=1, is_day_plan=False, position=10, game="quiz", title="سؤال اول", reward=1, enabled=True,
            config={"question": "سؤال اول؟", "options": ["الف", "ب"], "correct": 0},
        )
        Challenge.objects.create(weekday=1, is_day_plan=False, position=0, game="quiz", enabled=False)
        first_day = day_for(self.start + timedelta(days=1))
        next_week = first_day + timedelta(days=7)
        third_week = first_day + timedelta(days=14)
        self.assertEqual(status(self.user, preview_day=first_day)["today"]["title"], first.title)
        action(self.user, first_day, "start", None, preview_day=first_day)
        self.assertEqual(status(self.user, preview_day=next_week)["today"]["title"], first.title)
        action(self.user, first_day, "play", 1, challenge_id=first.pk, preview_day=first_day)
        self.assertEqual(status(self.user, preview_day=first_day)["today"]["title"], first.title)
        self.assertEqual(status(self.user, preview_day=next_week)["today"]["title"], original.title)
        other = get_user_model().objects.create(username="weekly-second", mobile="09120000000")
        self.assertEqual(status(other, preview_day=next_week)["today"]["title"], first.title)
        action(self.user, next_week, "start", None, preview_day=next_week)
        action(self.user, next_week, "play", original.config["correct"], challenge_id=original.pk, preview_day=next_week)
        self.assertIsNone(status(self.user, preview_day=third_week)["today"])
        with self.assertRaises(ValueError):
            action(self.user, third_week, "start", None, preview_day=third_week)

    def test_reordered_quiz_replaces_unanswered_attempt_but_not_completed_result(self):
        day = day_for(self.start + timedelta(days=1))
        old = Challenge.objects.get(weekday=1)
        action(self.user, day, "start", None, preview_day=day)
        old.position = 2
        old.save(update_fields=["position"])
        new = Challenge.objects.create(
            weekday=1, is_day_plan=False, position=1, game="quiz", title="سؤال جدید",
            config={"question": "متن سؤال جدید", "options": ["الف", "ب"], "correct": 0},
            enabled=True,
        )
        today = status(self.user, preview_day=day)["today"]
        self.assertEqual(today["challenge_id"], new.pk)
        self.assertEqual(today["game_data"]["question"], new.config["question"])
        self.assertEqual(Attempt.objects.get(user=self.user, day=day).challenge_id, old.pk)
        with self.assertRaisesMessage(ValueError, "سؤال تغییر کرده است"):
            action(self.user, day, "play", 0, challenge_id=old.pk, preview_day=day)
        self.assertIsNone(Attempt.objects.get(user=self.user, day=day).result)
        action(self.user, day, "play", 0, challenge_id=new.pk, preview_day=day)
        new.enabled = False
        new.save(update_fields=["enabled"])
        completed = status(self.user, preview_day=day)["today"]
        self.assertEqual(completed["challenge_id"], new.pk)
        self.assertTrue(completed["result"]["won"])

    def test_fixed_game_is_available_again_next_week(self):
        day = day_for(self.start)
        next_week = day + timedelta(days=7)
        action(self.user, day, "start", None, preview_day=day)
        action(self.user, day, "play", None, preview_day=day)
        self.assertEqual(status(self.user, preview_day=next_week)["today"]["game"], "wheel")
        action(self.user, next_week, "start", None, preview_day=next_week)
        self.assertEqual(Attempt.objects.filter(user=self.user, game="wheel").count(), 2)


@override_settings(MIDDLEWARE=[
    middleware for middleware in settings.MIDDLEWARE
    if middleware != "applications.log.middleware.RequestLogMiddleware"
])
class ChallengeManagerTests(TestCase):
    def setUp(self):
        ScoreRule.objects.create(code="SIGNUP", default_amount=0)
        action_ids = list(Actions.objects.filter(
            action__in=["ChallengeRead", "ChallengeUpdate"],
        ).values_list("pk", flat=True))
        role = Role.objects.create(title="مدیر چالش", action_ids=action_ids)
        self.manager = get_user_model().objects.create_superuser(
            username="challenge-manager", email="manager@example.test", password="test-password",
            nature="manager", role_ids=[role.pk],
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

    def test_manager_cannot_define_two_plans_for_one_day(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("app_challenge:create"), {
            "weekday": 1, "position": 20, "game": "attendance", "title": "چالش دوم", "reward": 1,
        }, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("weekday", response.context["form"].errors)
        self.assertEqual(Challenge.objects.filter(weekday=1).count(), 1)
        response = self.client.post(reverse("app_challenge:reward"), {"points": -1}, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("points", response.context["form"].errors)

    def test_manager_adds_items_only_to_matching_day_bank(self):
        self.client.force_login(self.manager)
        url = reverse("app_challenge:index")
        response = self.client.get(url, {"bank": "1"}, secure=True)
        self.assertContains(response, f"{url}?bank=1#challenge-editor")
        self.assertContains(response, f"{url}?bank=5#challenge-editor")
        self.assertNotContains(response, f"{url}?bank=0#challenge-editor")
        editor = response.context["editor"]
        self.assertEqual(editor.initial["weekday"], 1)
        self.assertEqual(editor.initial["game"], "quiz")
        self.assertEqual(editor.initial["position"], 1)

        for position in (1, 2):
            response = self.client.post(f"{url}?bank=1", {
                "weekday": 5, "game": "puzzle", "position": position, "title": f"سؤال {position}",
                "question": "متن سؤال؟", "option_0": "الف", "option_1": "ب", "correct": 1,
                "reward": 1, "enabled": "on",
            }, secure=True)
            self.assertRedirects(response, f"{url}#challenge-day-1", fetch_redirect_response=False)
        for position in (1, 2):
            response = self.client.post(f"{url}?bank=5", {
                "position": position, "title": f"پازل {position}", "puzzle_url": "/media/puzzle.png",
                "seconds": 50, "reward": 1, "enabled": "on",
            }, secure=True)
            self.assertRedirects(response, f"{url}#challenge-day-5", fetch_redirect_response=False)
        self.assertEqual(list(Challenge.objects.filter(weekday=1, is_day_plan=False).values_list(
            "position", "game",
        )), [(1, "quiz"), (2, "quiz")])
        self.assertEqual(list(Challenge.objects.filter(weekday=5, is_day_plan=False).values_list(
            "position", "game",
        )), [(1, "puzzle"), (2, "puzzle")])
        self.assertEqual(self.client.get(url, {"bank": "0"}, secure=True).status_code, 404)

    def test_manager_reorders_and_publishes_items_inline(self):
        self.client.force_login(self.manager)
        original = Challenge.objects.get(weekday=1)
        original.enabled = True
        original.save(update_fields=["enabled"])
        extra = Challenge.objects.create(
            weekday=1, is_day_plan=False, game="quiz", title="آیتم قابل جابه‌جایی",
            position=original.position, config=original.config,
        )
        other_day = Challenge.objects.get(weekday=5)
        url = reverse("app_challenge:bank_item_action", kwargs={"pk": extra.pk})
        self.assertEqual(self.client.get(url, secure=True).status_code, 405)
        response = self.client.post(url, {"operation": "up"}, secure=True, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("آیتم قابل جابه‌جایی", response.json()["html"])
        self.assertEqual(list(Challenge.objects.filter(weekday=1).values_list("pk", flat=True)), [extra.pk, original.pk])
        self.assertEqual(Challenge.objects.get(pk=other_day.pk).position, other_day.position)

        sunday = day_for(datetime(2026, 12, 6, 12, tzinfo=timezone.utc))
        self.assertEqual(status(self.manager, preview_day=sunday)["today"]["title"], original.title)
        enabled = self.client.post(url, {"operation": "enable"}, secure=True, HTTP_ACCEPT="application/json")
        self.assertEqual(enabled.status_code, 200)
        self.assertEqual(status(self.manager, preview_day=sunday)["today"]["title"], extra.title)
        disabled = self.client.post(url, {"operation": "disable"}, secure=True)
        self.assertRedirects(disabled, f"{reverse('app_challenge:index')}#challenge-day-1", fetch_redirect_response=False)
        self.assertEqual(status(self.manager, preview_day=sunday)["today"]["title"], original.title)
        extra.refresh_from_db()
        self.assertFalse(extra.enabled)

    def test_inline_publish_checks_configuration_and_bank_type(self):
        self.client.force_login(self.manager)
        invalid = Challenge.objects.create(weekday=1, is_day_plan=False, game="quiz")
        response = self.client.post(reverse("app_challenge:bank_item_action", args=[invalid.pk]), {
            "operation": "enable",
        }, secure=True, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 400)
        invalid.refresh_from_db()
        self.assertFalse(invalid.enabled)
        wheel = Challenge.objects.get(weekday=0)
        response = self.client.post(reverse("app_challenge:bank_item_action", args=[wheel.pk]), {
            "operation": "enable",
        }, secure=True, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 404)
