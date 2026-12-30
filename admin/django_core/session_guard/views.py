from datetime import timedelta
from django import forms
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.module_loading import import_string
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth import get_user_model
from django.http import JsonResponse
from .accounts import invalidate
from .models import Visit, Event, Block, Policy
from .engine import active, fingerprint, address


def rights(request):
    if not getattr(request,"user",None) or not request.user.is_authenticated:
        return set()
    adapter = getattr(settings,"GUARD_ACCESS",None)
    if adapter:
        return set(import_string(adapter)(request)["adminAccess"])
    return {"SessionRead","SessionBlock","SessionSettings","SessionAccount"} if request.user.is_superuser else set()


def alerts(request):
    if "SessionRead" in rights(request):
        return {"guard_alerts":Event.objects.filter(alert=True,acknowledged="").count()}
    return {}


class Rules(forms.ModelForm):
    class Meta:
        model = Policy
        fields = "__all__"


class Decision(forms.Form):
    reason = forms.CharField(label="دلیل مسدودسازی",max_length=250)
    hours = forms.TypedChoiceField(label="مدت",coerce=int,choices=[
        (1,"یک ساعت"),(24,"یک روز"),(168,"یک هفته"),(0,"تا رفع دستی")])
    ip = forms.GenericIPAddressField(label="آدرس IP",required=False)


@transaction.atomic
def change(request, access, decision, rules):
    data = request.POST
    action = data.get("action")
    actor = str(request.user.pk)
    ip = request.session_guard.ip
    visit = None
    if action=="account":
        if "SessionAccount" not in access:
            raise PermissionDenied
        reason = data.get("reason","").strip()
        if not reason or len(reason)>250 or data.get("confirm")!="yes":
            return "دلیل و تأیید قطع تمام نشست‌ها الزامی است."
        uid = data.get("account","").strip()
        if not uid.isascii() or not uid.isdecimal() or len(uid)>18:
            return "شناسه عددی حساب را وارد کنید."
        user = get_user_model().objects.select_for_update().filter(pk=uid).first()
        if not user or user.pk==request.user.pk or user.is_superuser:
            return "حساب پیدا نشد یا امکان مسدودسازی این حساب وجود ندارد."
        uid = str(user.pk)
        target = "uid:"+uid
        if Block.objects.filter(target=target).exists():
            return "این حساب قبلاً مسدود شده است."
        Block.objects.create(target=target,actor=actor,reason=reason)
        invalidate(user)
        description = f"بن حساب {uid} و لغو تمام نشست‌ها · {reason}"
    elif action=="rules":
        if "SessionSettings" not in access:
            raise PermissionDenied
        if not rules.is_valid():
            return "مقادیر تنظیمات را بررسی کنید."
        rules.instance.pk=1
        rules.save()
        description = "تغییر تنظیمات تشخیص"
    elif action=="ack":
        if "SessionBlock" not in access:
            raise PermissionDenied
        event = get_object_or_404(Event,pk=data.get("id"),alert=True)
        Event.objects.filter(pk=event.pk,acknowledged="").update(acknowledged=actor)
        description = f"بررسی هشدار {event.pk}"
    else:
        if action=="free":
            block = get_object_or_404(Block.objects.select_for_update(),pk=data.get("id"))
            permission = "SessionAccount" if block.target.startswith("uid:") else "SessionBlock"
            if permission not in access:
                raise PermissionDenied
            description = "رفع مسدودیت " + (block.target[3:] if block.target.startswith("ip:") else "نشست")
            if block.target.startswith("uid:"):
                description = "رفع بن حساب "+block.target[4:]
            if block.target.startswith("sid:"):
                visit = Visit.objects.filter(key=block.target[4:]).first()
            block.delete()
        elif action in ("ip","sid"):
            if "SessionBlock" not in access:
                raise PermissionDenied
            if not decision.is_valid():
                return "اطلاعات مسدودسازی را بررسی کنید."
            fields = decision.cleaned_data
            if action=="sid":
                visit = get_object_or_404(Visit,pk=data.get("id"))
                if visit.key==fingerprint("django",request.session.session_key):
                    return "امکان مسدودکردن نشست فعلی خودتان وجود ندارد."
                target = "sid:"+visit.key
                description = f"مسدودسازی نشست {visit.pk}"
            else:
                if not fields["ip"]:
                    return "آدرس IP را وارد کنید."
                value = address(fields["ip"])
                if value == ip:
                    return "برای جلوگیری از قطع دسترسی، IP فعلی خودتان قابل مسدودسازی نیست."
                target = "ip:"+value
                description = "مسدودسازی IP "+value
            hours = fields["hours"]
            Block.objects.update_or_create(target=target,defaults=dict(actor=actor,created=now(),
                until=now()+timedelta(hours=hours) if hours else None,reason=fields["reason"]))
            description += " · "+dict(Decision.base_fields["hours"].choices)[hours]+" · "+fields["reason"]
        else:
            raise PermissionDenied
    Event.objects.create(ip=ip,visit=visit,message=f"مدیر {actor} · {description}")
    return ""


@require_http_methods(["GET","POST"])
@csrf_protect
def index(request):
    access = rights(request)
    if "SessionRead" not in access:
        raise PermissionDenied
    tab = request.GET.get("tab","sessions")
    if tab=="count" and request.method=="GET":
        return JsonResponse(alerts(request),headers={"Cache-Control":"no-store"})
    if tab=="rules" and "SessionSettings" not in access:
        raise PermissionDenied
    policy = Policy.objects.filter(pk=1).first() or Policy(pk=1)
    rules = Rules(request.POST if request.POST.get("action")=="rules" else None,instance=policy)
    decision = Decision(request.POST if request.POST.get("action") in ("ip","sid") else None)
    error = ""
    if request.method=="POST":
        ident = request.POST.get("id","")
        if request.POST.get("action") in ("ack","sid","free") and not (ident.isascii() and ident.isdecimal() and len(ident)<19):
            raise PermissionDenied
        error = change(request,access,decision,rules)
        if not error:
            return redirect(request.get_full_path())
    q = request.GET.get("q","").strip()[:100]
    if tab=="blocks":
        rows = active().order_by("-created")
    elif tab in ("alerts","history"):
        rows = Event.objects.select_related("visit").order_by("-created")
        if tab=="alerts":
            rows = rows.filter(alert=True)
        if request.GET.get("visit","").isdecimal() and len(request.GET["visit"])<19:
            rows = rows.filter(visit_id=int(request.GET["visit"]))
    else:
        rows = Visit.objects.order_by("-seen")
        if q:
            rows = rows.filter(Q(account__icontains=q)|Q(ip__icontains=q)|Q(agent__icontains=q))
    params = request.GET.copy()
    params.pop("page",None)
    page = Paginator(rows,25).get_page(request.GET.get("page"))
    if tab == "sessions":
        targets = [target for v in page for target in ("ip:"+v.ip,"uid:"+v.account,"sid:"+v.key)]
        blocks = dict(active().filter(target__in=targets).values_list("target","pk"))
        users = get_user_model().objects.in_bulk([int(v.account) for v in page if v.account.isdecimal() and len(v.account)<=18])
        for visit in page:
            visit.account_banned = blocks.get("uid:"+visit.account)
            person = users.get(int(visit.account)) if visit.account.isdecimal() and len(visit.account)<=18 else None
            visit.account_label = (person.get_full_name() or getattr(person,"mobile","")) if person else ""
            visit.can_ban = bool(person and not person.is_superuser and person.pk!=request.user.pk and not visit.account_banned)
            visit.ip_banned = blocks.get("ip:"+visit.ip)
            visit.banned = blocks.get("sid:"+visit.key)
            own = visit.key==fingerprint("django",request.session.session_key or "")
            def control(kind,label,block,disabled,help_text):
                permission = "SessionAccount" if kind=="account" else "SessionBlock"
                if permission not in access:
                    disabled = "نیاز به مجوز "+permission
                elif block:
                    disabled = ""
                return dict(kind=kind,label=label,block=block,disabled=disabled,help=help_text)
            visit.controls = [
                control("account","کاربر",visit.account_banned,
                        "" if visit.can_ban else "حساب خودتان، محافظت‌شده یا ناموجود",
                        f"همه ورودهای حساب {visit.account} قطع می‌شود و تا رفع بن دستی نمی‌تواند دوباره وارد شود."),
                control("sid","نشست",visit.banned,
                        "نشست فعلی شما" if own else "نشست پایان یافته" if visit.ended else "",
                        f"فقط نشست شماره {visit.pk} بسته می‌شود. کاربر می‌تواند دوباره وارد شود."),
                control("ip","IP",visit.ip_banned,
                        "IP مشترک با مدیر فعلی" if visit.ip==request.session_guard.ip else "",
                        f"دسترسی همه کاربران از آدرس {visit.ip} مسدود می‌شود."),
            ]
    return render(request,"session_guard/index.html",dict(
        base=getattr(settings,"GUARD_BASE","session_guard/base.html"),tab=tab,
        page=page,query=params.urlencode(),
        rules=rules,decision=decision,error=error,q=q,can_block="SessionBlock" in access,
        can_account="SessionAccount" in access,
        can_config="SessionSettings" in access,own=fingerprint("django",request.session.session_key or ""),
        current_ip=request.session_guard.ip,**alerts(request)))
