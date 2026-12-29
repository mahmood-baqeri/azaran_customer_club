"""Presentation and queries for the manager's member and certificate panels."""
from datetime import date
from uuid import uuid4

import jdatetime
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery, Value
from django.db.models.functions import Cast, Coalesce, Concat
from django.db.models import CharField
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.factor.models import Factor
from applications.project.models import Project
from applications.score.models import UserScoreLog
from applications.setting.models import City
from .clean_data import user__clean__data
from .forms import user__form, user__filters
from .models import JobCertificate, MemberNote, UserProfile
from .repositories import user__store


def digits(value):
    return value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))


def parse_date(value):
    y, m, d = map(int, digits(value.strip()).replace("-", "/").split("/"))
    if y < 1700:
        return jdatetime.date(y, m, d).togregorian()
    return date(y, m, d)


def jalali(value):
    if not value:
        return ""
    if hasattr(value, "hour"):
        value = timezone.localtime(value).date()
    return jdatetime.date.fromgregorian(date=value).strftime("%Y/%m/%d")


def filter_fields(params):
    fields = user__filters(get_data=params)
    for group in fields["advanced"]:
        for field in group["items"]:
            if field["b"] == "date.html":
                field["hiddenValue"] = params.get(field["n"], "")
    return fields


def form_context(member, raw=None):
    fields = {item.get("n", "location"): item for item in user__form(user=member, raw_data=raw)}
    if raw is None:
        fields["birth_date"]["display"] = jalali(fields["birth_date"]["v"])
        note = getattr(getattr(member, "panel_note", None), "text", "")
    else:
        fields["birth_date"]["display"] = raw.get("birth_date", "")
        note = raw.get("note", "")
        for key in ("is_active", "is_mobile_verified"):
            fields[key]["checked"] = raw.get(key) in ("1", "true", "on")
    return {"fields": fields, "member": member, "note": note}


def validate_member(request, member):
    post = request.POST.copy()
    for key in ("mobile", "national_code", "post_code"):
        post[key] = digits(post.get(key, ""))
    errors = []
    if post.get("birth_date"):
        try:
            born = parse_date(post["birth_date"])
            if born > timezone.localdate():
                errors.append("تاریخ تولد نمی‌تواند در آینده باشد.")
            post["birth_date"] = born.isoformat()
        except (ValueError, OverflowError):
            errors.append("تاریخ تولد معتبر نیست.")
            post["birth_date"] = ""
    account, profile, messages, password = user__clean__data(post, request.FILES, current_user=member)
    errors.extend(messages)
    note = post.get("note", "").strip()
    if len(note) > 1000:
        errors.append("توضیحات حداکثر ۱۰۰۰ نویسه است.")
    if account:
        if not account["is_active"] and not note:
            errors.append("علت مسدودی را وارد کنید.")
        if member and member.pk == request.user.pk and not account["is_active"]:
            errors.append("نمی‌توانید حساب خودتان را مسدود کنید.")
        if profile["national_code"]:
            duplicate = UserProfile.objects.filter(national_code=profile["national_code"])
            if member:
                duplicate = duplicate.exclude(user=member)
            if duplicate.exists():
                errors.append("این کد ملی قبلاً ثبت شده است.")
        if profile["city_id"] and not City.objects.filter(
            pk=profile["city_id"], province_id=profile["province_id"]
        ).exists():
            errors.append("شهر باید متعلق به استان انتخاب‌شده باشد.")
        account["email"] = account["email"] or ""
        if not member:
            account["username"] = uuid4().hex
    return account, profile, errors, password


@transaction.atomic
def store_member(request, account, profile, item=None):
    user, password = user__store(request, account, profile, item=item, panel_edit=True)
    text = request.POST.get("note", "").strip()
    if text:
        MemberNote.objects.update_or_create(user=user, defaults={"text": text})
    elif item:
        MemberNote.objects.filter(user=user).delete()
    return user, password


def with_export_counts(qs):
    def count(rows):
        counts = rows.filter(user_id=OuterRef("pk")).order_by().values("user_id").annotate(n=Count("pk"))
        return Coalesce(Subquery(counts.values("n")), 0)
    projects = Project.objects.exclude(status="draft")
    return qs.annotate(
        invoices_ok=count(Factor.objects.filter(status="approved")),
        invoices_other=count(Factor.objects.exclude(status="approved")),
        projects_ok=count(projects.filter(status="approved")),
        projects_other=count(projects.exclude(status="approved")),
    )


@is_admin_required
def cities(request):
    RequiredAccess(request, "UserUpdate" if request.GET.get("mode") == "update" else
                   "UserCreate" if request.GET.get("mode") == "create" else "UserRead")
    province = request.GET.get("province", "")
    rows = City.objects.filter(province_id=int(province)).order_by("name").values("id", "name") if (
        province.isdecimal() and len(province) < 10
    ) else []
    return JsonResponse({"cities": list(rows)})


@is_admin_required
def certificates(request):
    RequiredAccess(request, "UserRead")
    query = digits(request.GET.get("q", "").strip())[:100]
    qs = JobCertificate.objects.filter(user__deleted_at__isnull=True).select_related("user", "user__relation_profile")
    member_id = request.GET.get("member")
    if member_id is not None:
        if not member_id.isdecimal() or len(member_id) > 18:
            return JsonResponse({"error": "شناسه عضو نامعتبر است."}, status=400)
        qs = qs.filter(user_id=int(member_id))
    if query:
        kinds = [k for k, title in JobCertificate.FileType.choices if query in title]
        qs = qs.annotate(person=Concat("user__first_name", Value(" "), "user__last_name")).filter(
            Q(person__icontains=query) | Q(user__mobile__icontains=query) |
            Q(user__referral_code__icontains=query) | Q(type__in=kinds) |
            Q(pk=int(query) if query.isdecimal() and len(query) <= 18 else -1)
        )
    states = {
        "pending": Q(is_verified=False, rejection_reason=""),
        "approved": Q(is_verified=True),
        "rejected": Q(is_verified=False) & ~Q(rejection_reason=""),
    }
    state = request.GET.get("status", "pending")
    totals = qs.aggregate(**{k: Count("pk", filter=v) for k, v in states.items()})
    if state in states:
        qs = qs.filter(states[state])
    else:
        state = "all"
    points = UserScoreLog.objects.filter(
        user_id=OuterRef("user_id"), transaction_code="PROFILE_JOB_DOCUMENTS",
        reference_type="job_certificate", reference_id=Cast(OuterRef("pk"), CharField()),
        direction="earned",
    ).order_by().values("amount")[:1]
    page = Paginator(qs.annotate(points=Subquery(points)).order_by("-created_at", "-pk"), 20).get_page(request.GET.get("page"))
    return render(request, "pages/user/certificates.html", {
        "page": page, "counts": totals, "state": state, "query": query, "total": sum(totals.values()),
    })
