from datetime import date, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from applications.score.models import UserScore, UserScoreLog

from .games import create_state, play, public_game
from .models import Attempt, Challenge, Progress, WeeklyReward


TEHRAN = ZoneInfo("Asia/Tehran")


def day_for(now):
    return now.astimezone(TEHRAN).date()


def current_streak(progress, today):
    if progress and progress.last_day in (today, today - timedelta(days=1)):
        return progress.streak
    return 0


def week_start(day):
    return day - timedelta(days=(day.weekday() + 2) % 7)


def cycle_index(start, today, size):
    return ((week_start(today) - week_start(start)).days // 7) % size


def available_challenges(user, today=None):
    today = today or day_for(timezone.now())
    plans = Challenge.objects.filter(is_day_plan=True, game__in=Challenge.ORDERED_GAMES)
    cyclic = {p.weekday: p for p in plans.only("weekday", "game", "cycle_start")
              if p.cycle_start or p.game == Challenge.Game.TREASURE}
    selected = []
    if cyclic:
        banks = {day: [] for day in cyclic}
        for day, game, pk in Challenge.objects.filter(
                weekday__in=cyclic, enabled=True).values_list("weekday", "game", "pk"):
            if game == cyclic[day].game:
                banks[day].append(pk)
        for day, ids in banks.items():
            if ids:
                selected.append(ids[cycle_index(cyclic[day].cycle_start or today, today, len(ids))])
    completed = Attempt.objects.filter(user=user, challenge_id=OuterRef("pk"), result__isnull=False)
    matching_plan = plans.filter(weekday=OuterRef("weekday"), game=OuterRef("game"))
    return Challenge.objects.filter(enabled=True).filter(
        Q(pk__in=selected)
        | (Q(is_day_plan=True) & ~Q(game__in=Challenge.ORDERED_GAMES))
        | (~Q(weekday__in=list(cyclic)) & Exists(matching_plan) & ~Exists(completed)),
    )


def _show_current_quiz(attempt, challenge):
    """Use the next question for an unanswered quiz without saving on a read."""
    if not attempt or attempt.game != Challenge.Game.QUIZ or attempt.result is not None:
        return attempt
    if challenge is None:
        return None
    if challenge.game == Challenge.Game.QUIZ and attempt.challenge_id != challenge.pk:
        attempt.challenge_id = challenge.pk
        attempt.snapshot = {
            **attempt.snapshot,
            "title": challenge.title,
            "description": challenge.description,
            "config": challenge.config,
            "reward": challenge.reward,
        }
    return attempt


def status(user, *, preview_day: date | None = None):
    now = timezone.now()
    today = preview_day if preview_day is not None else day_for(now)
    
    weekday = (today.weekday() + 2) % 7
    configured = {}
    for item in available_challenges(user, today):
        configured.setdefault(item.weekday, item)
    calendar_start = today - timedelta(days=weekday)
    records = {a.day: a for a in Attempt.objects.filter(
        user=user, day__range=(calendar_start, today),
    ).only("day", "challenge_id", "game", "snapshot", "state", "deadline", "result")}
    progress = Progress.objects.filter(user=user).first()
    challenge = configured.get(weekday)
    attempt = _show_current_quiz(records.get(today), challenge)
    result = {
        "date": today.isoformat(),
        "streak": current_streak(progress, today),
        "server_time": now.isoformat(),
        "calendar": [],
        "today": None,
    }
    for day, label in Challenge.Day.choices:
        date = calendar_start + timedelta(days=day)
        item = configured.get(day)
        previous = attempt if date == today else records.get(date)
        result["calendar"].append({
            "label": label, "date": date.isoformat(),
            "title": previous.snapshot["title"] if previous else (item.title if item else None),
            "game": previous.game if previous else (item.game if item else None),
            "completed": bool(previous and previous.result is not None),
            "today": date == today,
        })
    if attempt or challenge:
        title = attempt.snapshot["title"] if attempt else challenge.title
        description = attempt.snapshot["description"] if attempt else challenge.description
        game = attempt.game if attempt else challenge.game
        result["today"] = {
            "title": title, "description": description, "game": game,
            "challenge_id": attempt.challenge_id if attempt else challenge.pk,
            "game_data": public_game(attempt) if attempt else None,
            "deadline": attempt.deadline.isoformat() if attempt and attempt.deadline else None,
            "result": attempt.result if attempt else None,
        }
        if attempt and attempt.result and attempt.result.get("weekly_completed"):
            first_day = today - timedelta(days=6)
            if first_day < calendar_start:
                completed = Attempt.objects.filter(
                    user=user, day__range=(first_day, today), result__isnull=False,
                ).values_list("result", flat=True)
            else:
                completed = (record.result for record in records.values() if record.result is not None)
            result["today"]["result"] = {
                **attempt.result,
                "weekly_total": sum(item["points"] for item in completed) + attempt.result["weekly_bonus"],
            }
        if game == Challenge.Game.ATTENDANCE:
            result["today"]["attendance"] = Attempt.objects.filter(
                day=today, game=game, result__isnull=False,
            ).count()
    return result


@transaction.atomic
def action(user, day, operation, value, *, challenge_id: int | None = None, preview_day: date | None = None):
    get_user_model().objects.select_for_update().only("id").get(pk=user.pk)
    now = timezone.now()
    today = preview_day if preview_day is not None else day_for(now)
    if day != today:
        raise ValueError("روز چالش تغییر کرده است. صفحه را تازه کنید.")
    
    attempt = Attempt.objects.filter(user=user, day=today).first()
    if attempt and attempt.result is not None:
        return
    if operation == "start":
        if attempt:
            return
        challenge = available_challenges(user, today).filter(weekday=(today.weekday() + 2) % 7).first()
        if not challenge:
            raise ValueError("چالش انجام‌نشده‌ای برای امروز در دسترس نیست")
        config = challenge.config
        policy = WeeklyReward.objects.filter(pk=1).first()
        attempt = Attempt.objects.create(
            user=user, day=today, challenge=challenge, game=challenge.game,
            snapshot={"title": challenge.title, "description": challenge.description,
                      "config": config, "reward": challenge.reward,
                      "weekly_reward": policy.points if policy else 0},
            state=create_state(challenge.game, config),
            deadline=now + timedelta(seconds=config.get("seconds", 60))
            if challenge.game == Challenge.Game.PUZZLE else None,
        )
        if attempt.game != Challenge.Game.ATTENDANCE:
            return
    elif not attempt:
        raise ValueError("ابتدا چالش امروز را شروع کنید")

    update_fields = ["state", "result"]
    if attempt.game == Challenge.Game.QUIZ:
        old_challenge_id = attempt.challenge_id
        candidate = available_challenges(user, today).filter(weekday=(today.weekday() + 2) % 7).first()
        attempt = _show_current_quiz(attempt, candidate)
        if not attempt or challenge_id is None or challenge_id != attempt.challenge_id:
            raise ValueError("سؤال تغییر کرده است. صفحه را تازه کنید و پاسخ همان سؤال را بفرستید.")
        if attempt.challenge_id != old_challenge_id:
            update_fields.extend(["challenge", "snapshot"])

    result = play(attempt, value, now)
    if result is None:
        attempt.save(update_fields=["state"])
        return

    progress, _ = Progress.objects.get_or_create(user=user)
    streak = current_streak(progress, today)
    progress.streak = (0 if streak == 7 else streak) + 1
    progress.last_day = today
    progress.save(update_fields=["streak", "last_day"])
    bonus = attempt.snapshot["weekly_reward"] if progress.streak == 7 else 0
    score, _ = UserScore.objects.select_for_update().get_or_create(user=user)
    for points, reference in ((result["points"], "challenge_day"), (bonus, "challenge_week")):
        if points == 0:
            continue
        before = score.current_balance
        score.current_balance += points
        score.total_earned += points
        UserScoreLog.objects.create(
            user=user, transaction_code=UserScoreLog.TransactionCode.WEEKLY_CHALLENGE,
            direction=UserScoreLog.Direction.EARNED, amount=points,
            balance_before=before, balance_after=score.current_balance,
            reference_type=reference, reference_id=f"{attempt.pk}:{reference}",
            source=UserScoreLog.Source.SYSTEM, reason=attempt.snapshot["title"],
        )
    score.save(update_fields=["current_balance", "total_earned"])
    attempt.result = {**result, "weekly_bonus": bonus, "weekly_completed": progress.streak == 7,
                      "balance": score.current_balance}
    attempt.save(update_fields=update_fields)
