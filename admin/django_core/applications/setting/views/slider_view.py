from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg
from ..models import Slider
from ..panel import AUDIENCES, page_for, store_slide


@is_admin_required
def index(request):
    RequiredAccess(request, "SettingRead")
    rows = list(Slider.objects.all())
    q = request.GET.get("q", "").strip()
    previews = [(AUDIENCES[role], [s for s in rows if s.is_active and s.audience in ("all", role)])
                for role in ("executive", "seller")]
    for slide in rows:
        slide.role = AUDIENCES[slide.audience]
    matches = [s for s in rows if q.casefold() in s.title.casefold()]
    return render(request, "pages/setting/sliders.html", {
        "q": q, "previews": previews, "page": page_for(request, matches),
    })


def _editor(request, slide=None):
    limit = Slider.objects.count() + int(slide is None)
    values = slide or {"position": limit, "audience": "all", "is_active": True}
    error = ""
    if request.method == "POST":
        values = request.POST.dict()
        values["is_active"] = values.get("is_active") == "1"
        try:
            store_slide(request, slide.pk if slide else None)
        except (ValueError, OSError) as exc:
            error = str(exc) if isinstance(exc, ValueError) else "ذخیرهٔ تصویر انجام نشد."
        else:
            response_msg(request, messages.SUCCESS, "بنر ذخیره شد.")
            return redirect("setting:indexSlider")
    return render(request, "pages/setting/slide_editor.html", {
        "slide": slide, "values": values, "error": error, "limit": limit,
        "roles": AUDIENCES.items(), "destinations": Slider.Destination.choices,
    })


@is_admin_required
def create(request):
    RequiredAccess(request, "SettingCreate")
    return _editor(request)


@is_admin_required
def update(request, id):
    RequiredAccess(request, "SettingUpdate")
    return _editor(request, get_object_or_404(Slider, pk=id))


@is_admin_required
@require_POST
def delete(request, id):
    RequiredAccess(request, "SettingDelete")
    try:
        store_slide(request, id, remove=True)
    except ValueError as exc:
        response_msg(request, messages.ERROR, str(exc))
    else:
        response_msg(request, messages.SUCCESS, "بنر حذف شد.")
    return redirect("setting:indexSlider")
