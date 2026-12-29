import json
import logging
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, render
from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from .. import panel
from django.contrib import messages
from django.shortcuts import redirect
from applications.core.utils import response_msg
from applications.user.member_panel import digits
from ..clean_data import score_rule__clean__data
from ..models import ScoreRule, UserScoreLog
from ..repositories import score_rule__store, score_rule__delete, score_rule__toggle_active, seed_default_rules

logger = logging.getLogger(__name__)


@is_admin_required
def rule_index(request):
    RequiredAccess(request, "ScoreRuleRead")
    return panel.listing(request, "rule")


@is_admin_required
def rule_export(request):
    RequiredAccess(request, "ScoreRuleRead")
    return panel.export(request, "rule")


@is_admin_required
def rule_create(request):
    RequiredAccess(request, "ScoreRuleCreate")
    return _editor(request)


@is_admin_required
def rule_update(request, id):
    RequiredAccess(request, "ScoreRuleUpdate")
    return _editor(request, get_object_or_404(ScoreRule, pk=id))


def _editor(request, rule=None):
    errors = []
    values = rule or ScoreRule()
    if not rule and request.GET.get("code") in ("QA_QUESTION", "QA_ANSWER"):
        values.code = request.GET["code"]
        values.default_amount = 1 if values.code == "QA_QUESTION" else 2
        values.requires_approval = values.requires_reference = True
    metadata = json.dumps(values.metadata, ensure_ascii=False, indent=2)
    if request.method == "POST":
        values = request.POST.copy()
        metadata = values.get("metadata", "")
        if rule:
            values["code"] = rule.code
        for key in ("default_amount", "priority", "cap_count", "max_amount_per_period"):
            raw = digits(values.get(key, "").strip())
            values[key] = raw
            limit = 32767 if key == "priority" else 2147483647
            if raw and (not raw.isdecimal() or len(raw) > 10 or int(raw) > limit):
                errors.append("مقادیر عددی باید صحیح، نامنفی و در محدوده مجاز باشند.")
                break
        if not errors:
            try:
                clean, errors = score_rule__clean__data(values, current_rule=rule)
                if not errors:
                    for key in ("valid_from", "valid_until"):
                        if values.get(key) and clean[key] is None:
                            errors.append("تاریخ معتبر وارد کنید.")
                if not errors:
                    with transaction.atomic():
                        score_rule__store(clean, item=rule)
                    response_msg(request, messages.SUCCESS, "قاعده ذخیره شد.")
                    return redirect("app_score:rule_index")
            except IntegrityError:
                errors.append("این فعالیت قبلاً قاعده دارد.")
            except (ValueError, OverflowError):
                errors.append("تاریخ یا مقادیر قاعده معتبر نیست.")
    used = set(ScoreRule.objects.values_list("code", flat=True)) if not rule else set()
    return render(request, "pages/score/rule_editor.html", dict(
        rule=rule, values=values, metadata=metadata, errors=errors,
        codes=[pair for pair in UserScoreLog.TransactionCode.choices if pair[0] not in used],
        methods=ScoreRule.CalcType.choices, periods=ScoreRule.CapPeriod.choices))


@is_admin_required
def rule_delete(request, id):
    RequiredAccess(request, "ScoreRuleDelete")
    if request.method != "POST":
        response_msg(request, messages.ERROR, "درخواست نامعتبر")
        return redirect("app_score:rule_index")

    rule = get_object_or_404(ScoreRule, id=id)
    try:
        score_rule__delete(rule)
    except Exception:
        logger.exception("rule_delete failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در حذف قاعده")
        return redirect("app_score:rule_index")

    response_msg(request, messages.SUCCESS, "قاعده حذف شد")
    return redirect("app_score:rule_index")


# ═══════════════════════════════════════════════════════════
# TOGGLE ACTIVE
# ═══════════════════════════════════════════════════════════
@is_admin_required
def rule_toggle_active(request, id):
    RequiredAccess(request, "ScoreRuleUpdate")
    if request.method != "POST":
        return redirect("app_score:rule_index")

    rule = get_object_or_404(ScoreRule, id=id)
    is_active = score_rule__toggle_active(rule)
    response_msg(
        request, messages.SUCCESS,
        "قاعده فعال شد" if is_active else "قاعده غیرفعال شد",
    )
    return redirect("app_score:rule_index")


# ═══════════════════════════════════════════════════════════
# SEED DEFAULTS
# ═══════════════════════════════════════════════════════════
@is_admin_required
def rule_seed_defaults(request):
    RequiredAccess(request, "ScoreRuleCreate")
    if request.method != "POST":
        return redirect("app_score:rule_index")

    try:
        created = seed_default_rules()
    except Exception:
        logger.exception("rule_seed_defaults failed")
        response_msg(request, messages.ERROR, "خطا در ایجاد قواعد پیش‌فرض")
        return redirect("app_score:rule_index")

    if created:
        response_msg(request, messages.SUCCESS, f"{created} قاعده پیش‌فرض ایجاد شد")
    else:
        response_msg(request, messages.INFO, "همه‌ی قواعد از قبل وجود دارند")
    return redirect("app_score:rule_index")
