from django import forms
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from applications.core.decorators import is_admin_required

from .forms import ChallengeForm, WeeklyRewardForm
from .models import Attempt, Challenge, WeeklyReward


@require_safe
@is_admin_required
# @permission_required("challenge.view_challenge", raise_exception=True)
def index(request):
    return render(request, "pages/challenge/index.html", {
        "challenges": Challenge.objects.all(),
        "reward": WeeklyReward.objects.filter(pk=1).first(),
    })


@require_http_methods(["GET", "POST"])
@is_admin_required
def edit(request, pk=None):
    # permission = "challenge.change_challenge" if pk is not None else "challenge.add_challenge"
    # if not request.user.has_perm(permission):
    #     raise PermissionDenied
    challenge = get_object_or_404(Challenge, pk=pk) if pk is not None else None
    submitted = request.method == "POST"
    form = ChallengeForm(request.POST if submitted else None, request.FILES if submitted else None, instance=challenge)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(None, "ذخیره به دلیل تداخل با رکورد موجود انجام نشد. اطلاعات را بررسی کنید.")
        except OSError:
            form.add_error(None, "ذخیره تصویر انجام نشد. دوباره تلاش کنید.")
        else:
            messages.success(request, "چالش ذخیره شد.")
            return redirect("app_challenge:index")
    return render(request, "pages/challenge/edit.html", {"form": form, "challenge": challenge})


@require_http_methods(["GET", "POST"])
@is_admin_required
# @permission_required("challenge.change_weeklyreward", raise_exception=True)
def reward(request):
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
# @permission_required("challenge.view_attempt", raise_exception=True)
def attempts(request):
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
        "form": form, "page_obj": Paginator(records, 30).get_page(request.GET.get("page")),
        "query": query.urlencode(),
    })
