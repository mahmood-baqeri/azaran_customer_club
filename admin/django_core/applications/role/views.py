from collections import Counter, defaultdict

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, connection, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg
from applications.user.models import User
from .models import Actions, Role


GROUPS = {
    "Admin": "مدیران", "User": "اعضا", "Backend": "پنل مدیریت", "Role": "نقش‌ها",
    "Log": "گزارش فعالیت", "Setting": "تنظیمات", "Page": "صفحات", "Gift": "هدایا",
    "GiftOrder": "سفارش هدایا", "Promotion": "اقلام تبلیغاتی", "PromotionOrder": "سفارش اقلام",
    "ScoreRule": "قوانین امتیاز", "ScoreLog": "سوابق امتیاز", "UserScore": "امتیاز اعضا",
    "Notification": "اعلان‌ها", "Project": "پروژه‌ها", "Factor": "فاکتورها", "Learn": "آموزش",
    "Gallery": "گالری", "Faq": "سؤالات متداول", "Review": "نظرسنجی", "Support": "پشتیبانی",
    "Visit": "بازدید از کارخانه", "Challenge": "چالش‌ها",
}


def role_in_use(pk):
    if connection.features.supports_json_field_contains:
        return User.objects.filter(Q(role_ids__contains=[pk]) | Q(role_ids__contains=[str(pk)])).exists()
    return bool(assignments()[str(pk)])


def assignments():
    counts = Counter()
    for ids in User.objects.filter(role_ids__isnull=False).exclude(role_ids=[]).values_list("role_ids", flat=True).iterator():
        counts.update(set(map(str, ids or [])))
    return counts


@is_admin_required
def index(request):
    RequiredAccess(request, "RoleRead")
    q = request.GET.get("q", "").strip()
    roles = Role.objects.filter(title__icontains=q) if q else Role.objects.all()
    roles = roles.order_by("id" if request.GET.get("sort") == "asc" else "-id")
    try:
        size = max(1, min(100, int(request.GET.get("count", 10))))
    except ValueError:
        size = 10
    page = Paginator(roles, size).get_page(request.GET.get("page"))
    counts = assignments() if page else Counter()
    actions = dict(Actions.objects.values_list("pk", "title"))
    for role in page:
        role.users = counts[str(role.pk)]
        role.labels = [actions[i] for i in role.action_ids if i in actions]
    return render(request, "pages/role/index.html", {"page": page})


def editor(request, role=None):
    groups = defaultdict(list)
    valid = set()
    for action in Actions.objects.order_by("model", "pk"):
        groups[GROUPS.get(action.model, action.model or "سایر")].append(action)
        valid.add(action.pk)
    title = role.title if role else ""
    selected = set(role.action_ids if role else [])
    error = ""
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        submitted = set(request.POST.getlist("actions"))
        selected = {i for i in valid if str(i) in submitted}
        if not title or len(title) > 255:
            error = "عنوان نقش باید بین ۱ تا ۲۵۵ نویسه باشد."
        elif role and role.title == "مدیر عامل" and title != role.title:
            error = "نام این نقش قابل تغییر نیست."
        elif len(selected) != len(submitted) or request.POST.get("complete") != "1":
            error = "فهرست دسترسی‌ها معتبر نیست. صفحه را دوباره باز کنید."
        elif Role.objects.exclude(pk=role.pk if role else None).filter(title=title).exists():
            error = "این عنوان قبلاً ثبت شده است."
        else:
            try:
                with transaction.atomic():
                    target = Role.objects.select_for_update().get(pk=role.pk) if role else Role()
                    target.title = title
                    target.action_ids = sorted(selected)
                    target.save()
            except (IntegrityError, Role.DoesNotExist):
                error = "ذخیره انجام نشد. فهرست نقش‌ها را دوباره بررسی کنید."
            else:
                response_msg(request, messages.SUCCESS, "نقش با موفقیت ذخیره شد.")
                return redirect("role:index")
    return render(request, "pages/role/editor.html", {
        "role": role, "title": title, "groups": groups.items(),
        "selected": selected, "error": error,
    })


@is_admin_required
def create(request):
    RequiredAccess(request, "RoleCreate")
    return editor(request)


@is_admin_required
def update(request, id):
    RequiredAccess(request, "RoleUpdate")
    return editor(request, get_object_or_404(Role, pk=id))


@is_admin_required
@require_POST
@transaction.atomic
def delete(request, id):
    RequiredAccess(request, "RoleDelete")
    role = get_object_or_404(Role.objects.select_for_update(), pk=id)
    if role.title == "مدیر عامل":
        response_msg(request, messages.ERROR, "نقش مدیر عامل قابل حذف نیست.")
    elif role_in_use(id):
        response_msg(request, messages.ERROR, "ابتدا این نقش را از حساب‌های مرتبط بردارید.")
    else:
        role.delete()
        response_msg(request, messages.SUCCESS, "نقش حذف شد.")
    return redirect("role:index")

