from django.contrib import messages
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from applications.core.decorators import is_admin_required
from applications.core.keyValue import settingPhoto
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg
from ..models import Setting
from ..panel import KEYS, page_for, store_setting


@is_admin_required
def index(request):
    RequiredAccess(request, "SettingRead")
    q = request.GET.get("q", "").strip()
    rows = list(Setting.objects.order_by("pk" if request.GET.get("sort") == "asc" else "-pk"))
    matches = [row for row in rows if q.casefold() in
               f"{row.key} {row.get_key_display()} {row.value_text or ''}".casefold()]
    return render(request, "pages/setting/general.html", {
        "page": page_for(request, matches), "q": q, "photos": settingPhoto(),
        "available": KEYS.keys() - {row.key for row in rows},
    })


def _editor(request, row=None):
    error = ""
    if request.method == "POST":
        try:
            store_setting(request, row.pk if row else None)
        except ValueError as exc:
            error = str(exc)
        except IntegrityError:
            error = "این گزینه قبلاً ثبت شده است."
        except OSError:
            error = "ذخیرهٔ تصویر انجام نشد."
        else:
            response_msg(request, messages.SUCCESS, "تنظیم ذخیره شد.")
            return redirect("setting:index")
    used = set(Setting.objects.values_list("key", flat=True))
    choices = [(k, v) for k, v in KEYS.items() if k not in used]
    key = row.key if row else request.POST.get("key", "")
    return render(request, "pages/setting/general_editor.html", {
        "row": row, "choices": choices, "key": key, "error": error,
        "photos": settingPhoto(), "photo": key in settingPhoto(),
        "value": request.POST.get("theValue", row.value_text if row else ""),
    })


@is_admin_required
def create(request):
    RequiredAccess(request, "SettingCreate")
    return _editor(request)


@is_admin_required
def update(request, id):
    RequiredAccess(request, "SettingUpdate")
    return _editor(request, get_object_or_404(Setting, pk=id))
