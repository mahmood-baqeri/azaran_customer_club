from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from applications.core.requiredAccess import RequiredAccess
from applications.core.decorators import is_admin_required

from .panel import dashboard, save_puzzles, set_cycle
from .services import day_for, week_start
from .forms import ChallengeForm, WeeklyRewardForm
from .models import Attempt, Challenge, WeeklyReward


def _challenge_form(request, *, challenge=None, initial=None, bank_plan=None):
    submitted = request.method == "POST"
    form = ChallengeForm(
        request.POST if submitted else None,
        request.FILES if submitted else None,
        instance=challenge, initial=initial, bank_plan=bank_plan,
    )
    if not submitted:
        return form, None
    try:
        with transaction.atomic():
            if bank_plan is not None or challenge is not None:
                day = bank_plan.weekday if bank_plan is not None else challenge.weekday
                list(Challenge.objects.select_for_update().filter(weekday=day, is_day_plan=True))
            if not form.is_valid():
                return form, None
            saved = form.save()
            if bank_plan and saved.game == Challenge.Game.TREASURE:
                Challenge.objects.filter(pk=bank_plan.pk, cycle_start=None).update(
                    cycle_start=week_start(day_for(timezone.now())))
    except IntegrityError:
        form.add_error(None, "ذخیره به دلیل تداخل با رکورد موجود انجام نشد. اطلاعات را بررسی کنید.")
    except OSError:
        form.add_error(None, "ذخیره تصویر انجام نشد. دوباره تلاش کنید.")
    else:
        messages.success(request, "چالش ذخیره شد.")
        return form, saved
    return form, None


@require_http_methods(["GET", "POST"])
@is_admin_required
def index(request):
    RequiredAccess(request, "ChallengeRead")
    groups = {day: [] for day in Challenge.Day}
    plans = {}
    for item in Challenge.objects.all():
        groups[item.weekday].append(item)
        if item.is_day_plan:
            plans[item.weekday] = item

    index_url = reverse("app_challenge:index")
    editor = None
    target = request.GET.get("bank")
    if target or request.method == "POST":
        RequiredAccess(request, "ChallengeUpdate")
        day = next((day for day in plans if target == str(day)), None)
        plan = plans.get(day)
        if plan is None or not plan.has_item_bank:
            raise Http404
        position = max((item.position for item in groups[day] if item.game == plan.game), default=-1) + 1
        editor, saved = _challenge_form(request, initial={"position": position}, bank_plan=plan)
        if saved is not None:
            if request.POST.get("panel") == "cards":
                return redirect(f"{index_url}?day={saved.weekday}")
            return redirect(f"{index_url}#challenge-day-{saved.weekday}")

    editor_day = day if editor else None
    days = []
    for day, entries in groups.items():
        plan = plans.get(day)
        bank = [item for item in entries if plan and plan.has_item_bank and item.game == plan.game]
        archived = [item for item in entries if not item.is_day_plan and item not in bank]
        days.append({"day": day, "plan": plan, "bank": bank, "archived": archived})
    context = dashboard(days, request.GET)
    return render(request, "pages/challenge/index.html", {
        **context,
        "days": days,
        "reward": WeeklyReward.objects.filter(pk=1).first(),
        "editor": editor,
        "editor_plan": plans[editor_day] if editor else None,
        "editor_action": f"{index_url}?bank={target}" if editor else "",
    })


@require_POST
@is_admin_required
def bank_item_action(request, pk):
    RequiredAccess(request, "ChallengeRead")
    RequiredAccess(request, "ChallengeUpdate")
    item = get_object_or_404(Challenge.objects.only("weekday"), pk=pk)
    day = item.weekday
    destination = f"{reverse('app_challenge:index')}#challenge-day-{day}"
    if request.POST.get("panel") == "cards":
        destination = f"{reverse('app_challenge:index')}?day={day}"
    wants_json = request.headers.get("Accept") == "application/json"

    try:
        with transaction.atomic():
            plan = get_object_or_404(
                Challenge.objects.select_for_update(), weekday=day, is_day_plan=True,
                game__in=Challenge.ORDERED_GAMES,
            )
            bank = list(Challenge.objects.filter(weekday=day, game=plan.game))
            index = next((i for i, entry in enumerate(bank) if entry.pk == pk), None)
            if index is None:
                raise Http404
            entry = bank[index]
            operation = request.POST.get("operation")
            if operation in ("up", "down"):
                new_index = index + (-1 if operation == "up" else 1)
                if 0 <= new_index < len(bank):
                    bank[index], bank[new_index] = bank[new_index], bank[index]
                    positions = sorted({item.position for item in bank})
                    if len(positions) != len(bank):
                        positions = range(len(bank))
                    changed = []
                    for position, item in zip(positions, bank):
                        if item.position != position:
                            item.position = position
                            changed.append(item)
                    Challenge.objects.bulk_update(changed, ["position"])
                message = "ترتیب آیتم‌ها ذخیره شد."
            elif operation in ("enable", "disable"):
                enabled = operation == "enable"
                if enabled:
                    entry.clean()
                if entry.enabled != enabled:
                    entry.enabled = enabled
                    entry.save(update_fields=["enabled"])
                message = "آیتم فعال شد." if enabled else "آیتم غیرفعال شد."
            else:
                raise ValidationError("عملیات نامعتبر است.")
    except ValidationError as error:
        message = " ".join(error.messages)
        if wants_json:
            return JsonResponse({"message": message}, status=400)
        messages.error(request, message)
        return redirect(destination)

    if wants_json:
        html = render_to_string("pages/challenge/bank_table.html", {"bank": bank}, request=request)
        return JsonResponse({"html": html, "message": message})
    messages.success(request, message)
    return redirect(destination)


@require_http_methods(["GET", "POST"])
@is_admin_required
def edit(request, pk=None):
    RequiredAccess(request, "ChallengeUpdate")
    challenge = get_object_or_404(Challenge, pk=pk) if pk is not None else None
    bank_plan = None
    if challenge and not challenge.is_day_plan:
        bank_plan = get_object_or_404(
            Challenge, weekday=challenge.weekday, game=challenge.game, is_day_plan=True,
        )
        if not bank_plan.has_item_bank:
            raise Http404
    initial = {}
    if not challenge and request.GET.get("day") in {str(d.value) for d in Challenge.Day}:
        initial["weekday"] = int(request.GET["day"])
    form, saved = _challenge_form(request, challenge=challenge, bank_plan=bank_plan, initial=initial)
    if saved is not None:
        if saved.has_item_bank and request.POST.get("panel") == "cards":
            return redirect(f"{reverse('app_challenge:index')}?day={saved.weekday}")
        return redirect("app_challenge:index")
    return render(request, "pages/challenge/edit.html", {"form": form, "challenge": challenge})


@require_http_methods(["GET", "POST"])
@is_admin_required
def reward(request):
    RequiredAccess(request, "ChallengeUpdate")
    instance = WeeklyReward.objects.filter(pk=1).first()
    form = WeeklyRewardForm(request.POST if request.method == "POST" else None, instance=instance)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(None, "ذخیره به دلیل تداخل با رکورد موجود انجام نشد. اطلاعات را بررسی کنید.")
        else:
            messages.success(request, "پاداش هفته ذخیره شد.")
            return redirect("app_challenge:index")
    return render(request, "pages/challenge/reward.html", {"form": form})


class AttemptFilter(forms.Form):
    day = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}))
    game = forms.ChoiceField(required=False, choices=[("", "همه بازی‌ها"), *Challenge.Game.choices],
                             widget=forms.Select(attrs={"class": "form-control"}))


@require_safe
@is_admin_required
def attempts(request):
    RequiredAccess(request, "ChallengeUpdate")
    form = AttemptFilter(request.GET)
    records = Attempt.objects.select_related("user").defer("snapshot", "state").order_by("-day", "-pk")
    if form.is_valid():
        filters = form.cleaned_data
        if filters["day"]:
            records = records.filter(day=filters["day"])
        if filters["game"]:
            records = records.filter(game=filters["game"])
    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "pages/challenge/attempts.html", {
        "form": form, "page_obj": Paginator(records, 30).get_page(request.GET.get("page")), "games": Challenge.Game.choices,
        "query": query.urlencode(),
    })


def _bank_request(request, pk, handler):
    RequiredAccess(request, "ChallengeRead")
    RequiredAccess(request, "ChallengeUpdate")
    plan = get_object_or_404(Challenge, pk=pk, is_day_plan=True, game__in=Challenge.ORDERED_GAMES)
    try:
        message = handler(plan, request)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    except ValueError as error:
        messages.error(request, str(error))
    except OSError:
        messages.error(request, "ذخیره تصاویر انجام نشد.")
    else:
        messages.success(request, message)
    return redirect(f"{reverse('app_challenge:index')}?day={plan.weekday}")


@require_POST
@is_admin_required
def cycle(request, pk):
    return _bank_request(request, pk, set_cycle)


@require_POST
@is_admin_required
def bulk(request, pk):
    return _bank_request(request, pk, save_puzzles)
