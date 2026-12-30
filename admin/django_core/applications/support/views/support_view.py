import logging
from django.contrib import messages
from applications.core.panel_queries import counted_page
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell

from applications.core.decorators import is_admin_required
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg
from applications.user.member_panel import digits, jalali
from ..clean_data import close__clean__data
from ..models import Support
from ..panel import (Conversation, EditTicket, NewTicket, apply_reply, listing,
                     members, revision, search_people)
from ..repositories import support__change_status, support__close, support__delete

logger = logging.getLogger(__name__)


@is_admin_required
@require_GET
def support_index(request):
    RequiredAccess(request,"SupportRead")
    rows, context = listing(request.GET)
    context["page"] = counted_page(rows, context["size"], request.GET.get("page"), context["matched"])
    return render(request,"pages/support/all_supports.html",context)


@is_admin_required
@require_GET
def support_export(request):
    RequiredAccess(request,"SupportRead")
    rows, context = listing(request.GET)
    if context["filters"].errors:
        return HttpResponse("فیلترهای گزارش را بررسی کنید.",status=400)
    book = Workbook(write_only=True)
    sheet = book.create_sheet("پشتیبانی")
    sheet.sheet_view.rightToLeft = True
    sheet.append(["کد","موضوع","عضو","موبایل","آخرین پیام","وضعیت","دسته","اولویت","تعداد پیام","خوانده نشده","تاریخ ایجاد","بسته‌کننده","دلیل بستن"])
    for t in rows.select_related("closed_by").iterator(chunk_size=500):
        values = [t.pk,t.subject,t.user.full_name,t.user.mobile,
                  jalali(t.last_message_at)+timezone.localtime(t.last_message_at).strftime(" %H:%M"),
                  t.get_status_display(),t.get_category_display(),t.get_priority_display(),
                  t.msg_count,"بله" if t.unread else "خیر",jalali(t.created_at),
                  t.closed_by.full_name if t.closed_by else "",t.close_reason or ""]
        cells = []
        for value in values:
            cell = WriteOnlyCell(sheet,value=value)
            if isinstance(value,str):
                cell.data_type = "s"
            cells.append(cell)
        sheet.append(cells)
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = 'attachment; filename="tickets.xlsx"'
    book.save(response)
    return response


@is_admin_required
@require_GET
def member_search(request):
    RequiredAccess(request,"SupportCreate")
    term = digits(request.GET.get("q","").strip())[:100]
    rows = search_people(members(),term).order_by("pk")[:20] if len(term)>=2 else []
    return JsonResponse({"items":[{"id":u.pk,"label":u.full_name if u.full_name==u.mobile
        else f"{u.full_name} · {u.mobile}"} for u in rows]})


@is_admin_required
@require_http_methods(["GET","POST"])
def support_create(request):
    RequiredAccess(request,"SupportCreate")
    data = request.POST.copy() if request.method == "POST" else None
    files = dict(request.FILES.items()) if "first_message_file" in request.FILES else request.FILES
    if data is not None and "first_message_text" in data:
        data.setdefault("text",data["first_message_text"])
    if "first_message_file" in files:
        files["file"] = files["first_message_file"]
    form = NewTicket(data,files or None)
    if form.is_valid():
        ticket = form.create(request.user)
        response_msg(request,messages.SUCCESS,"تیکت ثبت شد.")
        return redirect("app_support:support_detail",id=ticket.pk)
    return render(request,"pages/support/editor.html",{"form":form})


@is_admin_required
@require_http_methods(["GET","POST"])
def support_update(request,id):
    RequiredAccess(request,"SupportUpdate")
    ticket = get_object_or_404(Support,pk=id)
    if ticket.status=="closed":
        return redirect("app_support:support_detail",id=id)
    form = EditTicket(request.POST if request.method=="POST" else None,instance=ticket)
    if form.is_valid():
        Support.objects.filter(pk=id).exclude(status="closed").update(**form.cleaned_data,updated_at=timezone.now())
        return redirect("app_support:support_detail",id=id)
    return render(request,"pages/support/editor.html",{"form":form,"ticket":ticket})


def chat(request,ticket,form=None,notice=""):
    thread = list(ticket.messages.select_related("sender").order_by("created_at","pk"))
    ids = [m.pk for m in thread if not m.is_admin_reply and not m.is_read]
    if ids:
        ticket.messages.filter(pk__in=ids,is_admin_reply=False,is_read=False).update(is_read=True)
    return render(request,"pages/support/support_detail.html",{
        "ticket":ticket,"thread":thread,"form":form or Conversation(ticket),"notice":notice,
    })


@is_admin_required
@require_GET
def support_detail(request,id):
    RequiredAccess(request,"SupportRead")
    return chat(request,get_object_or_404(Support.objects.select_related("user"),pk=id))


@is_admin_required
@require_POST
def support_send_message(request,id):
    RequiredAccess(request,"SupportUpdate")
    ticket = get_object_or_404(Support,pk=id)
    data = request.POST.copy()
    data.setdefault("status",ticket.status)
    data.setdefault("priority",ticket.priority)
    data.setdefault("revision",revision(ticket))
    data.setdefault("action","send")
    form = Conversation(ticket,data,request.FILES)
    if form.is_valid():
        try:
            apply_reply(id,request.user,form.cleaned_data)
        except ValueError as exc:
            form.add_error(None,str(exc))
            ticket.refresh_from_db()
            data["revision"] = revision(ticket)
        else:
            if request.headers.get("X-Requested-With")=="XMLHttpRequest":
                ticket.refresh_from_db()
                return chat(request,ticket,notice="پاسخ ارسال شد." if form.cleaned_data["text"] else "تغییرات ذخیره شد.")
            return redirect("app_support:support_detail",id=id)
    return chat(request,ticket,form)


@is_admin_required
def support_delete(request, id):
    RequiredAccess(request, "SupportDelete")
    if request.method != "POST":
        return redirect("app_support:support_index")

    try:
        support__delete(id)
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_support:support_detail", id=id)
    except Exception:
        logger.exception("support_delete failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در حذف")
        return redirect("app_support:support_detail", id=id)

    response_msg(request, messages.SUCCESS, "تیکت حذف شد")
    return redirect("app_support:support_index")


# ═══════════════════════════════════════════════════════════
# CHANGE STATUS
# ═══════════════════════════════════════════════════════════
@is_admin_required
def support_change_status(request, id):
    RequiredAccess(request, "SupportUpdate")
    if request.method != "POST":
        return redirect("app_support:support_detail", id=id)

    new_status = (request.POST.get("new_status") or "").strip()
    if new_status not in dict(Support.Status.choices):
        response_msg(request, messages.ERROR, "وضعیت نامعتبر است")
        return redirect("app_support:support_detail", id=id)

    try:
        support__change_status(id, new_status)
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_support:support_detail", id=id)
    except Exception:
        logger.exception("support_change_status failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در تغییر وضعیت")
        return redirect("app_support:support_detail", id=id)

    response_msg(request, messages.SUCCESS, "وضعیت تیکت به‌روزرسانی شد")
    return redirect("app_support:support_detail", id=id)


# ═══════════════════════════════════════════════════════════
# CLOSE
# ═══════════════════════════════════════════════════════════
@is_admin_required
def support_close(request, id):
    RequiredAccess(request, "SupportUpdate")
    if request.method != "POST":
        return redirect("app_support:support_detail", id=id)

    cleaned, errors = close__clean__data(request.POST)
    if errors:
        for e in errors:
            response_msg(request, messages.ERROR, e)
        return redirect("app_support:support_detail", id=id)

    try:
        support__close(id, closed_by=request.user, reason=cleaned["reason"])
    except ValueError as e:
        response_msg(request, messages.ERROR, str(e))
        return redirect("app_support:support_detail", id=id)
    except Exception:
        logger.exception("support_close failed id=%s", id)
        response_msg(request, messages.ERROR, "خطا در بستن تیکت")
        return redirect("app_support:support_detail", id=id)

    response_msg(request, messages.SUCCESS, "تیکت بسته شد")
    return redirect("app_support:support_detail", id=id)


