# Path: fastapi_core/views/user/auth.py

# admin/fastapi_core/views/user_auth.py

import uuid
from session_guard.accounts import version, banned
from session_guard.middleware import DENIED
from fastapi.responses import JSONResponse


async def guard_version(user):
    generation = await database_sync_to_async(version)(user.pk)
    if await database_sync_to_async(banned)(user.pk):
        return None
    return generation

from channels.db import database_sync_to_async
import re
from django.contrib.auth.hashers import make_password
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.mail import send_mail
from django.db import transaction
from django.utils.crypto import salted_hmac
from session_guard.accounts import invalidate
from applications.core.auth_limit import limit
from django.conf import settings
from fastapi import APIRouter, HTTPException, Depends, Request, Form
from django.db.models import Q
import jwt
from fastapi.responses import HTMLResponse
from django.utils import timezone
from datetime import timedelta

from applications.core.sms import sms_verification_code

from fastapi_core.conf.dependencyRequest import DependencyDataRequest
from fastapi_core.conf.response import error_response, success_response
from fastapi_core.schemas.user import CheckEmailSchema, CheckUsernameSchema
from fastapi_core.views.user.helper import create_access_token, create_refresh_token, encode_refresh
from fastapi_core.views.user.user import device_serialize, user_serialize
from applications.user.models import UserDevice, RefreshToken, VerificationCode, User
from fastapi_core.conf.config import SECRET_KEY, ALGORITHM, FORGET_RATE_LIMIT_SECONDS, FORGET_RATE_LIMIT_KEY, \
    VERIFY_MAX_ATTEMPTS, FORGET_RATE_LIMIT_KEY_PHONE

from user_agents import parse
from django.utils.translation import gettext_lazy as trans
from applications.core.validators import check_email


# ✅ ایمپورت سرویس‌های دعوت و امتیاز
from applications.user.services import process_referral_code, reward_referral_after_verification


router = APIRouter()


# ---------------------
# Login
# ---------------------
@router.get("/session/")
async def guard_status(request: Request):
    if not getattr(request.state,"guard_verified",False):
        return JSONResponse({"status":"Error"},status_code=401)
    return JSONResponse({"status":"Success"},headers={"Cache-Control":"no-store"})


def allowed(user):
    return user and user.is_active and not user.deleted_at and not banned(user.pk)


@database_sync_to_async
def issue_code(mobile, purpose):
    if not re.fullmatch(r"09[0-9]{9}",mobile):
        return error_response("شماره موبایل معتبر نیست",400)
    if limit("otp",mobile,90,1) or limit("otp_hour",mobile,3600,5):
        return error_response("برای درخواست کد جدید کمی صبر کنید.",429)
    user = User.objects.filter(mobile=mobile).first()
    if user and (not allowed(user) or user.nature=="manager" or user.is_superuser):
        return JSONResponse(DENIED,status_code=403)
    if user and purpose=="register":
        return error_response("شماره موبایل قبلاً استفاده شده است",400)
    verification,code = VerificationCode.create_code(mobile,purpose,ttl_seconds=180,code_length=4)
    try:
        sms_verification_code(mobile,code)
    except Exception:
        verification.delete()
        return error_response("ارسال پیامک انجام نشد.",503)
    return success_response("رمز موقت ارسال شد",{"existUser":bool(user)})


@router.post("/login/")
async def login(form: dict = Depends(DependencyDataRequest)):
    return await issue_code(str(form.get("mobile") or "").strip(),"login")


@router.post("/register/")
async def register(form: dict = Depends(DependencyDataRequest)):
    return await issue_code(str(form.get("mobile") or "").strip(),"register")


@router.post("/resend/")
async def resend(form: dict = Depends(DependencyDataRequest)):
    return await issue_code(str(form.get("identifier") or form.get("mobile") or "").strip(),"login")


@database_sync_to_async
@transaction.atomic
def consume(mobile,purpose,code):
    if purpose not in ("login","register") or not re.fullmatch(r"09[0-9]{9}",mobile):
        return None
    otp = VerificationCode.objects.select_for_update().filter(identifier=mobile,purpose=purpose,
        is_used=False).order_by("-pk").first()
    if not otp or not otp.verify(code):
        return None
    user,created = User.objects.get_or_create(mobile=mobile,defaults=dict(
        username=str(uuid.uuid4()),email=f"{mobile}@temp.local",is_active=True,
        is_staff=False,is_mobile_verified=True,password=make_password(None),password_changed_at=timezone.now()))
    if not allowed(user) or user.nature=="manager" or user.is_superuser:
        return None
    if not user.is_mobile_verified:
        user.is_mobile_verified=True
        user.save(update_fields=["is_mobile_verified"])
    return user


@router.post("/verify/")
async def verify(request: Request, form: dict = Depends(DependencyDataRequest)):
    user = await consume(str(form.get("mobile") or "").strip(),form.get("purpose","login"),str(form.get("code") or "").strip())
    if not user:
        return error_response("کد نامعتبر یا منقضی شده است.",400)
    await database_sync_to_async(reward_referral_after_verification)(user)
    return await start_session(request,user)


async def start_session(request,user):
    generation = await guard_version(user)
    if generation is None or not user.is_active or user.deleted_at:
        return JSONResponse(DENIED,status_code=403)
    device = await async_save_device(request,user)
    sid = uuid.uuid4().hex
    access = await create_access_token({"sub":user.username,"sid":sid,"guard_uid":str(user.pk),"g":generation})
    refresh = await create_refresh_token(user,sid,generation)
    request.state.guard_issued = (sid,user.pk)
    response = success_response("خوش آمدید",dict(access_token=access,device=device_serialize(device),
        user=await database_sync_to_async(user_serialize)(user)))
    response.set_cookie("refresh_token",refresh,httponly=True,secure=not settings.DEBUG or request.url.scheme=="https",samesite="Lax",max_age=172800,path="/")
    response.headers["Cache-Control"]="no-store"
    return response


@router.post("/logout/")
async def logout(request: Request):
    token = request.cookies.get("refresh_token")
    if token:
        await database_sync_to_async(RefreshToken.objects.filter(token=digest(token)).update)(revoked_at=timezone.now())
    response = success_response("با موفقیت خارج شدید")
    response.delete_cookie("refresh_token",path="/",secure=not settings.DEBUG or request.url.scheme=="https",httponly=True,samesite="Lax")
    return response


@router.post("/check-email/")
async def checkEmail(req: CheckEmailSchema):
    email = req.email
    if not check_email(email):
        return error_response("ایمیل معتبر نیست", status_code=400)
    user = await async_user_by_email(email)
    if user:
        return error_response("این ایمیل قبلاً استفاده شده است", status_code=400)
    else:
        return success_response("ایمیل آزاد است")


@router.post("/check-username/")
async def checkUsername(req: CheckUsernameSchema):
    username = req.username
    if len(username) < 2:
        return error_response("نام کاربری معتبر نیست", status_code=400)
    user = await async_user_by_username(username)
    if user:
        return error_response("این نام کاربری قبلاً استفاده شده است", status_code=400)
    else:
        return success_response("نام کاربری آزاد است")


# ---------------------
# Refresh
# ---------------------
def digest(token):
    return salted_hmac("club.refresh",token,algorithm="sha256").hexdigest()


@database_sync_to_async
@transaction.atomic
def refresh_user(token,payload):
    entry = RefreshToken.objects.select_for_update().select_related("user").filter(token=digest(token),
        revoked_at=None,expires_at__gt=timezone.now(),user__username=payload["sub"]).first()
    if entry and allowed(entry.user) and version(entry.user_id)==payload.get("g",0):
        replacement = encode_refresh(entry.user,payload["sid"],payload.get("g",0),entry.expires_at)
        entry.token = digest(replacement)
        entry.save(update_fields=["token"])
        return entry.user,replacement,max(1,int((entry.expires_at-timezone.now()).total_seconds()))


@router.post("/token/refresh/")
async def refresh_token(request: Request):
    token = request.cookies.get("refresh_token")
    if token:
        try:
            payload = jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
            if payload.get("type")=="refresh" and payload.get("sub") and payload.get("sid"):
                rotated = await refresh_user(token,payload)
                if rotated:
                    user,replacement,remaining = rotated
                    access = await create_access_token({"sub":user.username,"sid":payload["sid"],
                        "guard_uid":str(user.pk),"g":payload.get("g",0)})
                    response = success_response("",access)
                    response.set_cookie("refresh_token",replacement,httponly=True,secure=not settings.DEBUG or request.url.scheme=="https",samesite="Lax",max_age=remaining,path="/")
                    response.headers["Cache-Control"]="no-store"
                    return response
        except jwt.PyJWTError:
            pass
    return error_response("ورود مجدد لازم است.",401)


@database_sync_to_async
def recovery(email):
    if not email or limit("recovery",email,600,1):
        return
    user = User.objects.filter(email__iexact=email,is_superuser=True,is_staff=True).first()
    if allowed(user):
        token = signing.dumps([user.pk,default_token_generator.make_token(user)],salt="admin.reset")
        send_mail("بازیابی رمز","توکن بازیابی یک‌بارمصرف با اعتبار ده دقیقه\n"+token,None,[user.email],fail_silently=True)


@router.post("/forgot/")
async def forgot(form: dict = Depends(DependencyDataRequest)):
    await recovery(str(form.get("email") or "").strip().lower())
    return success_response("در صورت معتبر بودن حساب، پیام بازیابی ارسال خواهد شد.")


@database_sync_to_async
@transaction.atomic
def recovery_user(token,password=None):
    try:
        pk,proof = signing.loads(token,salt="admin.reset",max_age=600)
    except signing.BadSignature:
        return False
    user = User.objects.select_for_update().filter(pk=pk,is_superuser=True,is_staff=True).first()
    if not allowed(user) or not default_token_generator.check_token(user,proof):
        return False
    if password is not None:
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError
        try:
            validate_password(password,user)
        except ValidationError:
            return False
        invalidate(user)
        user.set_password(password)
        user.password_changed_at=timezone.now()
        user.save(update_fields=["password","password_changed_at"])
    return True


@router.post("/reset-token/", response_class=HTMLResponse)
async def reset_form(request: Request,token: str):
    if not await recovery_user(token):
        return HTMLResponse("توکن معتبر نیست",status_code=400)
    from html import escape
    response = HTMLResponse(f'<html lang="fa" dir="rtl"><meta charset="utf-8"><form method="post" action="reset-password"><input type="hidden" name="token" value="{escape(token)}"><label>رمز جدید<input type="password" name="new_password" autocomplete="new-password" required></label><button>تغییر رمز</button></form></html>')
    response.headers["Cache-Control"]="no-store"
    response.headers["Referrer-Policy"]="no-referrer"
    return response


@router.post("/reset-password")
async def reset_password(token: str = Form(...),new_password: str = Form(...)):
    if not await recovery_user(token,new_password):
        return error_response("توکن یا رمز جدید معتبر نیست.",400)
    return success_response("رمز تغییر کرد.")


@database_sync_to_async
def password_user(mobile,password):
    if not re.fullmatch(r"09[0-9]{9}",mobile) or not password or len(password)>4096 or limit("password",mobile,900,5):
        return None
    user = User.objects.filter(mobile=mobile).first()
    if not user:
        make_password(password)
        return None
    if allowed(user) and user.nature!="manager" and not user.is_superuser and password != user.username and user.check_password(password):
        return user


@router.post("/login-password/")
async def login_with_password(request: Request,form: dict = Depends(DependencyDataRequest)):
    user = await password_user(str(form.get("mobile") or form.get("username") or "").strip(),str(form.get("password") or ""))
    if not user:
        return error_response("شماره موبایل یا رمز عبور اشتباه است.",401)
    return await start_session(request,user)


@database_sync_to_async
def async_user_by_email(email):
    return User.objects.filter(email=email).first()


@database_sync_to_async
def async_user_by_username(username):
    return User.objects.filter(username=username).first()


# ذخیره device
@database_sync_to_async
def async_save_device(request, user):
    user_agent_string = request.headers.get('User-Agent','')
    user_agent = parse(user_agent_string)
    device_name = user_agent.device.family or "دستگاه ناشناس"
    device_type = user_agent.device.model or "مدل ناشناس"
    ip_address = request.client.host

    device = UserDevice.objects.create(
        user=user,
        device_name=device_name,
        device_type=device_type,
        ip_address=ip_address,
        user_agent=user_agent_string
    )
    return device


@database_sync_to_async
def async_userScoreRemain(user):
    return user.userScoreKasb() - user.userScoreKarj()