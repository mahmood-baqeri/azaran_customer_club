from pathlib import Path
from uuid import uuid4

from django.core.files.storage import default_storage
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from applications.core.review_panel import validate_upload
from .models import Challenge
from .services import cycle_index, day_for, week_start


def dashboard(days, params):
    today = day_for(timezone.now())
    raw = params.get("week", "")
    offset = min(int(raw), 520) if raw.isdecimal() and len(raw) <= 3 else 0
    selected = None
    for row in days:
        plan = row["plan"]
        if not plan:
            continue
        cards = row["bank"] if plan.has_item_bank else [plan]
        active = [card for card in cards if card.enabled]
        row["count"] = len(active)
        row["weekly"] = bool(plan.cycle_start or plan.game == Challenge.Game.TREASURE)
        if active and plan.has_item_bank and not row["weekly"] and offset >= len(active):
            row["exhausted"] = True
        elif active:
            index = (cycle_index(plan.cycle_start or today, today, len(active)) + offset) % len(active)
            row.update(current=active[index], number=index + 1)
        if plan.has_item_bank and params.get("day") == str(plan.weekday):
            selected = row
    return {"selected": selected, "offset": offset, "previous": max(offset - 1, 0),
            "following": min(offset + 1, 520)}


@transaction.atomic
def set_cycle(plan, request):
    row = get_object_or_404(Challenge.objects.select_for_update(), pk=plan.pk,
                            is_day_plan=True, game=plan.game)
    mode = request.POST.get("mode")
    if mode == "weekly":
        row.cycle_start = week_start(day_for(timezone.now()))
    elif mode == "personal" and row.game != Challenge.Game.TREASURE:
        row.cycle_start = None
    else:
        raise ValueError("نوع چرخه معتبر نیست.")
    row.save(update_fields=["cycle_start"])
    return "برنامهٔ نمایش ذخیره شد."


def save_puzzles(plan, request):
    files = request.FILES.getlist("images")
    if plan.game != Challenge.Game.PUZZLE or not 1 <= len(files) <= 10:
        raise ValueError("بین یک تا ده تصویر پازل انتخاب کنید.")
    for upload in files:
        validate_upload(upload, limit=5)
    saved = []
    try:
        with transaction.atomic():
            plan = get_object_or_404(Challenge.objects.select_for_update(), pk=plan.pk,
                                     is_day_plan=True, game=Challenge.Game.PUZZLE)
            cards = list(Challenge.objects.select_for_update().filter(weekday=plan.weekday, game=plan.game))
            position = cards[-1].position + 1
            for index, upload in enumerate(files):
                path = Path(upload.name)
                name = default_storage.save(f"challenge/{uuid4().hex}{path.suffix.lower()}", upload)
                saved.append(name)
                if request.POST.get("mode") == "replace" and index < len(cards):
                    card = cards[index]
                else:
                    card = Challenge(weekday=plan.weekday, is_day_plan=False, game=plan.game,
                                     reward=plan.reward, description=plan.description, position=position)
                    position += 1
                card.title = path.stem.strip()[:100] or f"پازل {index+1}"
                card.config = {"image": default_storage.url(name),
                               "seconds": card.config.get("seconds", plan.config.get("seconds", 60))}
                card.enabled = True
                card.full_clean()
                card.save()
    except Exception:
        for name in saved:
            default_storage.delete(name)
        raise
    return f"{len(files)} تصویر پازل ثبت شد."
