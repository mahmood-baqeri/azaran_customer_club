from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from applications.core.decorators import is_admin_required
from applications.core.processors import adminAccess
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg

from ..models import Learn, LearnCategory
from ..video_forms import CategoryForm, VideoForm


def filtered_videos(params):
    videos = Learn.objects.select_related("category").defer("full_text")
    category = params.get("category", "")
    if category.isascii() and category.isdecimal() and len(category) <= 18:
        videos = videos.filter(category_id=int(category))
    query = params.get("q", "").strip()[:150]
    if query:
        audience = [key for key, title in Learn.Audience.choices if query in title]
        filters = Q(title__icontains=query) | Q(category__title__icontains=query) | Q(audience__in=audience)
        complete = Q(category__isnull=False) & ~Q(video="")
        states = {
            "منتشر شده": complete & Q(is_active=True, category__is_active=True),
            "غیرفعال": complete & Q(is_active=False),
            "دسته غیرفعال": complete & Q(is_active=True, category__is_active=False),
            "ناقص": ~complete,
        }
        for label, condition in states.items():
            if query in label:
                filters |= condition
        videos = videos.filter(filters)
    return videos.order_by("-created_at", "-pk")


@is_admin_required
@require_safe
def learn_index(request):
    RequiredAccess(request, "LearnRead")
    page = Paginator(filtered_videos(request.GET), 25).get_page(request.GET.get("page"))
    return render(request, "pages/learn/videos.html", {
        "page": page, "categories": LearnCategory.objects.all(),
    })


@is_admin_required
@require_safe
def learn_detail(request, id):
    RequiredAccess(request, "LearnRead")
    item = get_object_or_404(Learn.objects.select_related("category"), pk=id)
    if "LearnUpdate" in adminAccess(request)["adminAccess"]:
        return _video_form(request, item)
    return render(request, "pages/learn/video_detail.html", {"item": item})


@is_admin_required
@require_http_methods(["GET", "POST"])
def learn_create(request):
    RequiredAccess(request, "LearnCreate")
    return _video_form(request)


@is_admin_required
@require_http_methods(["GET", "POST"])
def learn_update(request, id):
    RequiredAccess(request, "LearnUpdate")
    return _video_form(request, get_object_or_404(Learn, pk=id))


def _video_form(request, item=None):
    form = VideoForm(request.POST if request.method == "POST" else None, request.FILES if request.method == "POST" else None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        response_msg(request, messages.SUCCESS, "ویدیو ذخیره شد.")
        return redirect("app_learn:learn_index")
    return render(request, "pages/learn/video_form.html", {"form": form, "item": item})


@is_admin_required
@require_safe
def category_index(request):
    RequiredAccess(request, "LearnRead")
    categories = LearnCategory.objects.annotate(total=Count("videos")).order_by("title")
    query = request.GET.get("q", "").strip()[:100]
    if query:
        categories = categories.filter(title__icontains=query)
    return render(request, "pages/learn/categories.html", {
        "page": Paginator(categories, 25).get_page(request.GET.get("page")),
    })


@is_admin_required
@require_http_methods(["GET", "POST"])
def category_edit(request, id=None):
    RequiredAccess(request, "LearnUpdate" if id is not None else "LearnCreate")
    item = get_object_or_404(LearnCategory, pk=id) if id is not None else None
    form = CategoryForm(request.POST if request.method == "POST" else None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        response_msg(request, messages.SUCCESS, "دسته ذخیره شد.")
        return redirect("app_learn:category_index")
    return render(request, "pages/learn/category_form.html", {"form": form, "item": item})

