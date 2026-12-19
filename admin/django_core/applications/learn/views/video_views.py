from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg

from ..models import Learn, LearnCategory
from ..video_forms import CategoryForm, VideoForm


@is_admin_required
@require_safe
def learn_index(request):
    RequiredAccess(request, "LearnRead")
    queryset = Learn.objects.select_related("category").defer("full_text")
    category = request.GET.get("category", "")
    if category.isascii() and category.isdecimal() and len(category) <= 18:
        queryset = queryset.filter(category_id=int(category))
    page = Paginator(queryset, 25).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "pages/learn/videos.html", {
        "page": page, "categories": LearnCategory.objects.all(),
        "category": category, "query": query.urlencode(),
    })


@is_admin_required
@require_safe
def learn_detail(request, id):
    RequiredAccess(request, "LearnRead")
    item = get_object_or_404(Learn.objects.select_related("category"), pk=id)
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
    form = VideoForm(request.POST if request.method == "POST" else None, request.FILES, instance=item)
    if request.method == "POST" and form.is_valid():
        video = form.save()
        response_msg(request, messages.SUCCESS, "ویدیو ذخیره شد.")
        return redirect("app_learn:learn_detail", id=video.pk)
    return render(request, "pages/learn/video_form.html", {"form": form, "item": item})


@is_admin_required
@require_safe
def category_index(request):
    RequiredAccess(request, "LearnRead")
    return render(request, "pages/learn/categories.html", {"categories": LearnCategory.objects.all()})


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
