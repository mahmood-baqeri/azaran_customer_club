from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Subquery, OuterRef
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from applications.core.decorators import is_admin_required
from applications.core.processors import adminAccess
from applications.core.requiredAccess import RequiredAccess
from applications.core.utils import response_msg
from applications.user.member_panel import digits
from ..models import Notification, NotificationTarget
from ..panel import Announcement, filtered, members, named
from ..repositories import notification__store, notification__send, notification__cancel, notification__delete


EDITABLE = {"test","draft","scheduled","cancelled","failed"}


@is_admin_required
@require_GET
def member_search(request):
    if not {"NotificationCreate","NotificationUpdate"}.intersection(adminAccess(request)["adminAccess"]):
        RequiredAccess(request,"NotificationCreate")
    query = digits(request.GET.get("q","").strip())[:100]
    rows = named(members(),query).order_by("pk")[:20] if len(query)>=2 else []
    return JsonResponse({"items":[{"id":u.pk,"label":u.full_name if u.full_name==u.mobile
        else f"{u.full_name} · {u.mobile}"} for u in rows]})


@is_admin_required
@require_GET
def notification_index(request):
    RequiredAccess(request,"NotificationRead")
    first = NotificationTarget.objects.filter(notification_id=OuterRef("pk")).order_by("pk")
    rows = filtered(request.GET).annotate(
        first_name=Subquery(first.values("user__first_name")[:1]),
        last_name=Subquery(first.values("user__last_name")[:1]),
        mobile=Subquery(first.values("user__mobile")[:1]),
    )
    count = request.GET.get("count")
    page = Paginator(rows,int(count) if count in ("10","20","50","100") else 20).get_page(request.GET.get("page"))
    fields = [("status","وضعیت"),("priority","اولویت"),("target_type","گیرنده"),("notification_type","نوع اعلان")]
    return render(request,"pages/notification/all_notifications.html",{
        "page":page,"filters":[(key,title,Notification._meta.get_field(key).choices,request.GET.get(key))
                               for key,title in fields],
    })


def editor(request, item=None, readonly=False):
    updating = request.method=="POST"
    form = Announcement(request.POST if updating else None,request.FILES or None,item=item)
    publish = updating and request.POST.get("action") == "publish"
    if publish:
        RequiredAccess(request,"NotificationUpdate")
    if publish and form.is_valid() and form.cleaned_data.get("scheduled_at"):
        form.add_error("scheduled_at","برای انتشار فوری، زمان برنامه‌ریزی را خالی کنید.")
    if updating and form.is_valid():
        try:
            with transaction.atomic():
                if item:
                    item = get_object_or_404(Notification.objects.select_for_update(),pk=item.pk)
                    if item.status not in EDITABLE or form.cleaned_data["revision"] != item.updated_at.isoformat():
                        response_msg(request,messages.ERROR,"اعلان تغییر کرده است. آخرین نسخه را بررسی کنید.")
                        return redirect("notification:notification_index")
                saved = notification__store(request,form.cleaned_data,item)
                if publish:
                    notification__send(saved)
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            notice = "اعلان در برنامه منتشر شد." if publish else (
                "اعلان آزمایشی فقط در پنل ذخیره شد." if saved.status == "test" else "اعلان ذخیره شد.")
            response_msg(request,messages.SUCCESS,notice)
            return redirect("notification:notification_index")
    if updating:
        selected = form.cleaned_data.get("target_users",[])
    elif item:
        selected = [target.user for target in item.targets.select_related("user").order_by("pk")]
    else:
        selected = []
    readers = []
    read_ids = set()
    rate = 0
    if item and item.status == "sent":
        seen = item.states.filter(is_read=True)
        readers = seen.select_related("user").order_by("-read_at")[:50]
        if selected:
            read_ids = set(seen.values_list("user_id",flat=True))
        if item.total_recipients:
            rate = round(100 * item.total_reads / item.total_recipients,1)
    return render(request,"pages/notification/notification_detail.html",{
        "readers":readers, "read_ids":read_ids, "read_rate":rate,
        "item":item,"form":form,"selected":selected,"readonly":readonly,
        "revision":item.updated_at.isoformat() if item else "",
        "can_send":bool(item and item.status in ("draft","scheduled")),
        "can_delete":bool(item and item.status in EDITABLE),
    })


@is_admin_required
@require_http_methods(["GET","POST"])
def notification_create(request):
    RequiredAccess(request,"NotificationCreate")
    return editor(request)


@is_admin_required
@require_GET
def notification_detail(request,id):
    RequiredAccess(request,"NotificationRead")
    item = get_object_or_404(Notification,pk=id)
    readonly = item.status not in EDITABLE or "NotificationUpdate" not in adminAccess(request)["adminAccess"]
    return editor(request,item,readonly)


@is_admin_required
@require_http_methods(["GET","POST"])
def notification_update(request,id):
    RequiredAccess(request,"NotificationUpdate")
    item = get_object_or_404(Notification,pk=id)
    if item.status not in EDITABLE:
        return redirect("notification:notification_detail",id=id)
    return editor(request,item)


def action(request,id,operation,notice):
    try:
        with transaction.atomic():
            item = get_object_or_404(Notification.objects.select_for_update(),pk=id)
            if item.status not in EDITABLE or request.POST.get("revision") != item.updated_at.isoformat():
                raise ValueError("اعلان تغییر کرده یا قابل تغییر نیست. دوباره بررسی کنید.")
            operation(item)
    except ValueError as error:
        response_msg(request,messages.ERROR,str(error))
    else:
        response_msg(request,messages.SUCCESS,notice)
    return redirect("notification:notification_index")


@is_admin_required
@require_POST
def notification_send_action(request,id):
    RequiredAccess(request,"NotificationUpdate")
    return action(request,id,notification__send,"اعلان در برنامه منتشر شد.")


@is_admin_required
@require_POST
def notification_cancel_action(request,id):
    RequiredAccess(request,"NotificationUpdate")
    return action(request,id,notification__cancel,"اعلان لغو شد.")


@is_admin_required
@require_POST
def notification_delete(request,id):
    RequiredAccess(request,"NotificationDelete")
    return action(request,id,notification__delete,"اعلان حذف شد.")


@is_admin_required
def notification_export(request):
    RequiredAccess(request, "NotificationRead")

    qs = filtered(request.GET)

    wb = Workbook()
    ws = wb.active
    ws.title = "نوتیفیکیشن‌ها"
    ws.sheet_view.rightToLeft = True

    headers = [
        "#", "عنوان", "متن", "نوع هدف‌گیری", "نوع نوتیفیکیشن",
        "اولویت", "وضعیت", "تعداد گیرندگان", "تعداد خوانده",
        "نرخ خواندن ٪", "زمان ارسال", "زمان انقضا",
        "نوع اقدام", "سازنده", "تاریخ ایجاد",
    ]
    ws.append(headers)

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="4472C4")
    for cell in ws[1]:
        cell.font = head_font
        cell.fill = head_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for n in qs.iterator():
        rate = (
            round((n.total_reads / n.total_recipients) * 100, 1)
            if n.total_recipients else 0
        )
        ws.append([
            n.id,
            n.title,
            (n.body or "")[:200],
            n.get_target_type_display(),
            n.get_notification_type_display(),
            n.get_priority_display(),
            n.get_status_display(),
            n.total_recipients,
            n.total_reads,
            rate,
            n.sent_at.strftime("%Y-%m-%d %H:%M") if n.sent_at else "",
            n.expires_at.strftime("%Y-%m-%d %H:%M") if n.expires_at else "",
            n.action_type or "",
            (n.created_by.full_name if n.created_by else "") or "",
            n.created_at.strftime("%Y-%m-%d %H:%M") if n.created_at else "",
        ])

        for cell in ws[ws.max_row]:
            if cell.data_type == "f":
                cell.data_type = "s"
    for col_cells in ws.columns:
        length = max(len(str(c.value or "")) for c in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = min(max(length + 2, 10), 60)

    filename = f"notifications_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(resp)
    return resp

