# Path: fastapi_core/views/user/user.py


import asyncio
import re
import jwt
import logging

from datetime import datetime, timedelta
from django.utils import timezone

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async

from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.db.models import Q, prefetch_related_objects
from django.utils.dateparse import parse_date

from fastapi import (
    APIRouter,
    HTTPException,
    Depends,
    Body,
    Request,
    Form,
)

from applications.core.validators import is_valid_iranian_national_code

from fastapi_core.conf.fileManager import (
    get_file_url,
    handle_save_file,
)

from applications.user.models import (
    RefreshToken,
    User,
    UserDevice,
    UserProfile,
    UserInvitation,
)

from fastapi_core.conf.dependencyRequest import DependencyDataRequest
from fastapi_core.conf.response import success_response, error_response
from fastapi_core.schemas.user import LogoutSchema
from fastapi_core.views.user.helper import get_current_user

from applications.project.models import Project
from applications.factor.models import Factor
from applications.gift.models import GiftOrder
from applications.promotion.models import PromotionOrder
from applications.support.models import Support
from applications.gallery.models import Gallery
from applications.visit.models import RequestVisit
from applications.faq.models import FAQ
from applications.review.models import ReviewQuestion, ReviewTopic, ReviewSubmission

router = APIRouter()
logger = logging.getLogger(__name__)



def _location_name(obj):
    if not obj:
        return None
    return getattr(obj, "name", None) or getattr(obj, "title", None) or str(obj)


#############################################################################################
# سریالایزر کاربر
#############################################################################################
def user_serialize(user, include_full_information=False):
    score   = user.get_score

    # ------- داده‌های پایه (همیشه) -------
    base_data = {
        "uuid": str(user.uuid),
        "name": user.full_name,
        "firstname": user.first_name,
        "lastname": user.last_name,
        "short_name": user.short_name,
        "avatar": get_file_url(user.avatar),
        # "date_joined": user.date_joined.isoformat() if user.date_joined else None,
        # "last_active_at": user.last_active_at.isoformat() if user.last_active_at else None,
        "nature": user.nature,
        "nature_display": user.get_nature_display(),

        "level": user.level_info,

        "score": {
            "current_balance": score.current_balance,
            "total_earned": score.total_earned,
            "total_spent": score.total_spent,
        } if score else None,

      
    }

    # ------- فقط در /me/ -------
    if include_full_information:
        inviter = user.get_inviter
        profile = user.get_profile_info
    
        # stats مورد علاقه‌مندی
        try:
            from applications.user.models import FavoriteQuestion
            favorite_answers_count = user.user_favorite_answers.count()
            total_active_questions = FavoriteQuestion.objects.filter(is_active=True).count()
            has_answered_all_favorites = (
                True if total_active_questions == 0
                else user.user_favorite_answers.filter(question__is_active=True).count()
                     >= total_active_questions
            )
        except Exception:
            favorite_answers_count = 0
            has_answered_all_favorites = False

        base_data.update({
            "profile": _profile_serialize(profile),
            "mobile": user.mobile,
            "is_mobile_verified": user.is_mobile_verified,
            "referral_code": user.referral_code,
            "invited_by": {
                "uuid": str(inviter.uuid),
                "name": inviter.full_name,
                "mobile": inviter.mobile,
                "referral_code": inviter.referral_code,
            } if inviter else None,
            "favorite_answers_count": favorite_answers_count,
            "has_answered_all_favorites": has_answered_all_favorites,
            "job_certificates": _job_certificates_serialize(user),
        })

    return base_data


def _profile_serialize(profile):
    if not profile:
        return None
    return {
        "national_code": profile.national_code,
        "birth_date": profile.birth_date.isoformat() if profile.birth_date else None,
        "gender": profile.gender,
        "gender_display": profile.get_gender_display() if profile.gender else None,
        "address": profile.address,
        "post_code": profile.post_code,
        "province": {
            "id": profile.province_id,
            "name": _location_name(profile.province),
        } if profile.province_id else None,
        "city": {
            "id": profile.city_id,
            "name": _location_name(profile.city),
        } if profile.city_id else None,
        "job_title": profile.job_title,
        "company_name": profile.company_name,
    }


def _job_certificates_serialize(user):
    from .job_certificate import job_certificate_serialize

    return [job_certificate_serialize(cert) for cert in user.user_job_certificates.all()]




#############################################################################################
# سریالایزر دستگاه
#############################################################################################
def device_serialize(device):
    return {
        "id": device.id,
        "device_name": device.device_name,
        "device_type": device.device_type,
        "ip_address": device.ip_address,
        "user_agent": device.user_agent,
        "is_active": device.is_active,
    }


#############################################################################################
#############################################################################################
#############################################################################################
#############################################################################################
#############################################################################################
#############################################################################################
#############################################################################################
#############################################################################################
# خروج
#############################################################################################
@router.post("/logout/")
async def logout(res: LogoutSchema):
    refresh_token = res.refresh_token
    if not refresh_token or refresh_token == "undefined":
        return error_response("توکن بازخوانی نامعتبر است")

    await async_logout(refresh_token)
    return success_response("با موفقیت خارج شدید")


#############################################################################################
# دستگاه‌ها
#############################################################################################
@router.get("/devices/")
async def list_devices(user=Depends(get_current_user)):
    devices = await async_get_devices(user)
    return success_response("همه‌ی دستگاه‌های کاربر", devices)


@router.post("/logout_device/{device_id}/")
async def logout_device(device_id: int, user=Depends(get_current_user)):
    try:
        await async_logout_device(id=device_id, user=user)
        return {"message": "دستگاه با موفقیت خارج شد"}
    except UserDevice.DoesNotExist:
        raise HTTPException(status_code=404, detail="دستگاه یافت نشد")


@router.post("/logout_all/")
async def logout_all_devices(user=Depends(get_current_user)):
    await async_logout_all_devices(user)
    return {"message": "همه‌ی دستگاه‌ها با موفقیت خارج شدند"}


#############################################################################################
# پروفایل
#############################################################################################
def _serialize_profile_with_completion(user):
    from applications.user.models import FavoriteQuestion

    data = user_serialize(user)
    profile = user.get_profile_info
    active_count = FavoriteQuestion.objects.filter(is_active=True).count()
    answered_count = user.user_favorite_answers.filter(question__is_active=True).count() if active_count else 0
    data["profile_completion"] = {
        "birthDate": bool(profile and profile.birth_date),
        "docs": user.user_job_certificates.filter(is_verified=True).exists(),
        "address": bool(profile and profile.address and profile.province_id and profile.city_id),
        "favorites": answered_count >= active_count,
    }
    return data


@router.get("/profile/")
async def profile(current_user: User = Depends(get_current_user)):
    return success_response("اطلاعات کاربر", await database_sync_to_async(_serialize_profile_with_completion)(current_user))


@router.post("/profile/role/")
async def set_profile_role(form: dict = Depends(DependencyDataRequest), user: User = Depends(get_current_user)):
    nature = form.get("nature")
    if nature not in ("seller", "executive"):
        return error_response("نقش کاربری نامعتبر است", status_code=400)

    updated = await User.objects.filter(pk=user.pk, nature="user").aupdate(nature=nature)
    if not updated and not await User.objects.filter(pk=user.pk, nature=nature).aexists():
        return error_response("نقش کاربری قبلاً تعیین شده است", status_code=409)

    from applications.gallery.models import Gallery
    await Gallery.objects.filter(user_id=user.pk).exclude(user_nature=nature).aupdate(user_nature=nature)
    user.nature = nature
    return success_response("نقش کاربری ثبت شد", await database_sync_to_async(user_serialize)(user))


@router.post("/profile/update/")
async def profileUpdate(form: dict = Depends(DependencyDataRequest), user: User = Depends(get_current_user)):
    firstname = form.get("firstname")
    lastname = form.get("lastname")
    gender = form.get("gender")
    mobile = form.get("mobile")
    birth_day = form.get("birth_day")
    national_code = form.get("national_code")
    address = form.get("address")
    post_code = form.get("post_code")
    job_title = form.get("job_title")
    company_name = form.get("company_name")
    province_id = form.get("province_id")
    city_id = form.get("city_id")
    nature = form.get("nature")
    referral_code = form.get("referral_code")

    if nature is not None and nature not in ("seller", "executive"):
        return error_response("نقش کاربری نامعتبر است", status_code=400)
    if nature and user.nature == "manager":
        return error_response("تغییر نقش این حساب مجاز نیست", status_code=403)

    # ------- فیلدهای اجباری -------
    if not firstname:
        return error_response("نام الزامی است", status_code=400)
    if not lastname:
        return error_response("نام خانوادگی الزامی است", status_code=400)

    # ------- ولیدیشن کد ملی (فرمت + تکراری) -------
    if national_code:  # اگر خالی یا None باشد از این بلوک رد می‌شود
        national_code = str(national_code).strip()

        if not is_valid_iranian_national_code(national_code):
            return error_response("کد ملی نامعتبر است", status_code=400)

        # آیا این کد ملی برای پروفایل دیگری ثبت شده؟
        is_taken = await database_sync_to_async(
            lambda: UserProfile.objects
                .filter(national_code=national_code)
                .exclude(user=user)
                .exists()
        )()
        if is_taken:
            return error_response("کد ملی وارد شده قبلاً برای کاربر دیگری ثبت شده است", status_code=400)
     
    # ------- ولیدیشن موبایل (چون روی User هم unique است) -------
    if mobile:
        mobile = str(mobile).strip()
        if mobile != user.mobile:
            if not re.fullmatch(r"09\d{9}", mobile):
                return error_response("شماره موبایل نامعتبر است", status_code=400)
        
            is_mobile_taken = await database_sync_to_async(
                lambda: User.objects.filter(mobile=mobile).exclude(pk=user.pk).exists()
            )()
            if is_mobile_taken:
                return error_response("شماره موبایل وارد شده قبلاً ثبت شده است", status_code=400)
            
     # ------- ذخیره -------          
    await async_profileUpdate(
        user, firstname, lastname, gender, mobile, birth_day,
        national_code, address, post_code, job_title, company_name,
        province_id, city_id, nature
    )

    if referral_code:
        try:
            from applications.user.services import process_referral_code
            await database_sync_to_async(process_referral_code)(user, referral_code)
        except Exception as e:
            print("[referral] failed:", e)

    return success_response("به‌روزرسانی شد", await database_sync_to_async(user_serialize)(user))


@sync_to_async
def async_profileUpdate(
    user, firstname, lastname, gender, mobile, birth_day,
    national_code, address, post_code, job_title, company_name,
    province_id, city_id, nature
):
    from datetime import datetime

    user.first_name = firstname
    user.last_name = lastname
    if mobile: user.mobile = mobile
    if nature: user.nature = nature
    user.save()

    profile = user.get_profile_info
    if not profile:
        from applications.user.models import UserProfile
        profile = UserProfile.objects.create(user=user)

    if gender is not None: profile.gender = gender

    if birth_day is not None:
        if birth_day == "":
            profile.birth_date = None
        else:
            try:
                profile.birth_date = datetime.strptime(birth_day, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                return error_response("تاریخ تولد نامعتبر است", status_code=400)

    # کد ملی هم همین رفتار
    if national_code is not None:
        profile.national_code = national_code or None
        
    profile.address        = address if address is not None else profile.address
    profile.post_code      = post_code if post_code is not None else profile.post_code
    profile.job_title      = job_title if job_title is not None else profile.job_title
    profile.company_name   = company_name if company_name is not None else profile.company_name

    if province_id is not None:
        profile.province_id = province_id or None
    if city_id is not None:
        profile.city_id = city_id or None
        
    profile.save()

    profile.refresh_from_db(fields=["birth_date"])


#############################################################################################
# تمام اطلاعات کاربر
#############################################################################################
@router.get("/full_information/")
async def get_my_full_profile(user: User = Depends(get_current_user)):
    """
    دریافت اطلاعات جامع کاربر در یک درخواست واحد (بهینه با Prefetch).
    """
    try:
        data = await _get_full_information(user.id)
        return success_response("پروفایل کامل کاربر", data)
    except Exception:
        logger.exception("get_my_full_profile failed")
        return error_response("خطا در دریافت اطلاعات پروفایل")


@sync_to_async
def _get_full_information(user_id: int):
    # ۱. واکشی هوشمندانه کاربر با تمام روابط (جلوگیری از N+1)
    user = (
        User.objects
        .select_related(
            "relation_profile",              # reverse OneToOne → UserProfile
            "relation_profile__province",    # FK درون UserProfile
            "relation_profile__city",        # FK درون UserProfile
            "relation_score",                # reverse OneToOne → Score
        )
        .prefetch_related(
            "user_job_certificates",
            "user_favorite_answers",
            "user_gift_orders__gift",        # gift داخل gift_order
            "user_promotion_orders",
            "user_supports",
            "user_gallery_posts",
            "user_visit_requests__visit",
            "user_faqs",
            "review_answers",
            "user_score_logs",
            "relation_sent_invitations",     # ← ✅ کاما اینجا الزامی
        )
        .get(id=user_id)
    )

    # ۲. سریالایزر پایه (اطلاعات پروفایل، مدارک و ...)
    base_data = user_serialize(user, include_full_information=True)

    # ─────────────────────────────────────────────
    # ۳. محاسبه آمار (از دیتای پیش‌واکشی‌شده در حافظه - بدون کوئری اضافی)
    # ─────────────────────────────────────────────

    # Fetch only the activity belonging to the current user role.
    projects = []
    factors = []
    if user.nature == User.UserNature.EXECUTIVE:
        prefetch_related_objects([user], "user_projects")
        projects = list(user.user_projects.all())
    elif user.nature == User.UserNature.SELLER:
        prefetch_related_objects([user], "user_factors")
        factors = list(user.user_factors.all())
    gift_orders = list(user.user_gift_orders.all())
    promo_orders = list(user.user_promotion_orders.all())
    supports = list(user.user_supports.all())
    gallery = list(user.user_gallery_posts.all())
    visits = list(user.user_visit_requests.all())
    faqs = list(user.user_faqs.all())
    reviews = list(user.review_answers.all())
    invitations = list(user.relation_sent_invitations.all())

    # شمارش در حافظه (O(N) - بسیار سریع)
    projects_stats = {
        "total": len(projects),
        "pending": sum(1 for p in projects if p.status == Project.Status.PENDING),
        "approved": sum(1 for p in projects if p.status == Project.Status.APPROVED),
        "rejected": sum(1 for p in projects if p.status == Project.Status.REJECTED),
    }

    factors_stats = {
        "total": len(factors),
        "pending": sum(1 for f in factors if f.status == Factor.Status.PENDING),
        "approved": sum(1 for f in factors if f.status == Factor.Status.APPROVED),
        "rejected": sum(1 for f in factors if f.status == Factor.Status.REJECTED),
    }

    gift_orders_stats = {
        "total": len(gift_orders),
        "pending": sum(1 for g in gift_orders if g.status == GiftOrder.Status.PENDING),
        "shipped": sum(1 for g in gift_orders if g.status == GiftOrder.Status.SHIPPED),
        "delivered": sum(1 for g in gift_orders if g.status == GiftOrder.Status.DELIVERED),
    }

    promo_orders_stats = {
        "total": len(promo_orders),
        "pending": sum(1 for p in promo_orders if p.status == PromotionOrder.Status.PENDING),
        "delivered": sum(1 for p in promo_orders if p.status == PromotionOrder.Status.DELIVERED),
    }

    supports_stats = {
        "total": len(supports),
        "open": sum(1 for s in supports if s.status == Support.Status.OPEN),
        "in_progress": sum(1 for s in supports if s.status == Support.Status.IN_PROGRESS),
        "closed": sum(1 for s in supports if s.status == Support.Status.CLOSED),
    }

    gallery_stats = {
        "total": len(gallery),
        "approved": sum(1 for g in gallery if g.status == Gallery.Status.APPROVED),
        "pending": sum(1 for g in gallery if g.status == Gallery.Status.PENDING),
    }

    visits_stats = {
        "total": len(visits),
        "pending": sum(1 for v in visits if v.status == RequestVisit.Status.PENDING),
        "approved": sum(1 for v in visits if v.status == RequestVisit.Status.APPROVED),
    }

    # نظرسنجی
    # نکته: برای بررسی تعداد سوالات فعال، یک کوئری جدا می‌زنیم (چون برای هر کاربر واکشی نمی‌شود)
    published_topics = ReviewTopic.objects.filter(is_active=True, questions__is_active=True).distinct()
    total_active_reviews = published_topics.count()
    completed_reviews = ReviewSubmission.objects.filter(user=user, topic__in=published_topics).count()
    has_answered_all_reviews = completed_reviews >= total_active_reviews

    invitation_stats = {
        "total_sent": len(invitations),
        "successful": sum(1 for i in invitations if i.invited_user_id is not None),
        "rewarded": sum(1 for i in invitations if i.is_rewarded),
    }

    # ۴. ساخت خروجی نهایی آمار
    role_activity = None
    if user.nature == User.UserNature.SELLER:
        role_activity = {"kind": "factor", "total": factors_stats["total"]}
    elif user.nature == User.UserNature.EXECUTIVE:
        role_activity = {"kind": "project", "total": projects_stats["total"]}

    base_data["stats"] = {
        "role_activity": role_activity,
        "projects": projects_stats,
        "factors": factors_stats,
        "gift_orders": gift_orders_stats,
        "promotion_orders": promo_orders_stats,
        "supports": supports_stats,
        "gallery": gallery_stats,
        "visits": visits_stats,
        "faqs_count": len(faqs),
        "reviews": {
            "answered_count": completed_reviews,
            "total_active": total_active_reviews,
            "has_answered_all": has_answered_all_reviews,
        },
        "invitations": invitation_stats,
    }

    # ─────────────────────────────────────────────
    # ۵. آخرین فعالیت‌ها (با مرتب‌سازی روی دیتای حافظه)
    # ─────────────────────────────────────────────
    
    # مرتب‌سازی در حافظه (چون از قبل لود شده‌اند)
    recent_projects = sorted(projects, key=lambda x: x.created_at, reverse=True)[:3]
    recent_factors = sorted(factors, key=lambda x: x.created_at, reverse=True)[:3]
    recent_gifts = sorted(gift_orders, key=lambda x: x.created_at, reverse=True)[:3]
    
    # برای لاگ‌های امتیاز، چون ممکن است زیاد باشند، از خود دیتابیس با limit استفاده می‌کنیم
    # اما چون prefetch کردیم، مرتب‌سازی در حافظه هم سریع است
    recent_score_logs = sorted(
        list(user.user_score_logs.all()), 
        key=lambda x: x.created_at, 
        reverse=True
    )[:5]

    base_data["recent_projects"] = [
        {
            "id": p.id,
            "title": p.title,
            "type_display": p.get_type_display(),
            "status_display": p.get_status_display(),
            "created_at": p.created_at.isoformat() if p.created_at else None,
        } for p in recent_projects
    ]

    base_data["recent_factors"] = [
        {
            "id": f.id,
            "invoice_number": f.invoice_number,
            "status_display": f.get_status_display(),
            "amount": f.amount,
            "created_at": f.created_at.isoformat() if f.created_at else None,
        } for f in recent_factors
    ]

    base_data["recent_gift_orders"] = [
        {
            "id": g.id,
            "gift_title": g.gift.title if g.gift else "هدیه",
            "status_display": g.get_status_display(),
            "created_at": g.created_at.isoformat() if g.created_at else None,
        } for g in recent_gifts
    ]

    base_data["recent_score_logs"] = [
        {
            "id": log.id,
            "code_display": log.get_transaction_code_display(),
            "direction": log.direction,
            "amount": log.amount,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        } for log in recent_score_logs
    ]

    return base_data


#############################################################################################
# آپلود آواتار
#############################################################################################
@router.post("/profile/uploadavatar/")
async def uploadAvatar(form: dict = Depends(DependencyDataRequest), user: User = Depends(get_current_user)):
    avatar = form.get("avatar")

    if avatar is None:
        return error_response("آواتار الزامی است", status_code=400)

    await async_uploadAvatar(user, avatar)
    return success_response("به‌روزرسانی شد", await database_sync_to_async(user_serialize)(user))


@sync_to_async
def async_uploadAvatar(user, avatar):
    user.avatar.name = handle_save_file(avatar)
    user.save(update_fields=["avatar"])


#############################################################################################
# رمز عبور
#############################################################################################
@router.post("/changepass/")
async def changePassword(
        newPassword: str = Form(...),
        confirmPassword: str = Form(...),
        currentPassword: str = Form(...),
        user: User = Depends(get_current_user)):

    if not currentPassword:
        return error_response("رمز عبور فعلی الزامی است", status_code=400)

    if not newPassword:
        return error_response("رمز عبور جدید الزامی است", status_code=400)

    if not confirmPassword:
        return error_response("تکرار رمز عبور الزامی است", status_code=400)

    if confirmPassword != newPassword:
        return error_response("تکرار رمز عبور مطابقت ندارد", status_code=400)

    if not await async_changePassword(user.pk, currentPassword, newPassword):
        return error_response("رمز عبور فعلی اشتباه است", status_code=400)
    return success_response("رمز عبور تغییر کرد")


@database_sync_to_async
@transaction.atomic
def async_changePassword(user_id, current_password, new_password):
    user = User.objects.select_for_update().get(pk=user_id)
    if not user.check_password(current_password):
        return False

    from session_guard.accounts import invalidate
    invalidate(user)
    user.set_password(new_password)
    user.password_changed_at = timezone.now()
    user.save(update_fields=["password", "password_changed_at"])
    return True


#############################################################################################
# تنظیم رمز اولیه
#############################################################################################
@router.post("/profile/set-password/")
async def setInitialPassword(
    form: dict = Depends(DependencyDataRequest),
    user: User = Depends(get_current_user)
):
    password = form.get("password")
    if not password or len(password) < 6:
        return error_response("رمز عبور باید حداقل 6 کاراکتر باشد", status_code=400)

    if not await async_setPassword(user,password):
        return error_response("برای تغییر رمز، رمز فعلی را وارد کنید.",status_code=403)
    return success_response("رمز عبور تنظیم شد")


@sync_to_async
@transaction.atomic
def async_setPassword(user, password):
    user = User.objects.select_for_update().get(pk=user.pk)
    if user.has_usable_password():
        return False
    user.set_password(str(password))
    user.password_changed_at = timezone.now()
    user.save(update_fields=["password", "password_changed_at"])
    return True


#############################################################################################
# بررسی توکن
#############################################################################################
@router.post("/checktoken/")
async def checkToken(user: User = Depends(get_current_user)):
    if user is None:
        return error_response("توکن منقضی شده است", status_code=400)
    return success_response("کاربر معتبر است")


#############################################################################################
# توابع کمکی پایگاه داده
#############################################################################################
@database_sync_to_async
def async_get_devices(user):
    return UserDevice.objects.filter(user=user, is_active=True)


@database_sync_to_async
def async_logout_device(id, user):
    device = UserDevice.objects.get(id=id, user=user)
    device.is_active = False
    device.save(update_fields=["is_active"])


@database_sync_to_async
def async_logout_all_devices(user):
    devices = UserDevice.objects.filter(user=user, is_active=True)
    devices.update(is_active=False)


@database_sync_to_async
def async_logout(refresh_token):
    token_entry = RefreshToken.objects.filter(token=refresh_token).first()
    if token_entry:
        token_entry.delete()
        

#############################################################################################
# لیست کاربران - Async Pagination + Filters + Full Information
#############################################################################################

@router.get("/get_all/")
async def get_users(
    request: Request,
    admin: User = Depends(get_current_user),
):
    # دسترسی مدیر
    if admin.nature != "manager":
        return error_response(
            "دسترسی غیرمجاز است",
            status_code=403
        )

    params = request.query_params

    # Pagination
    try:
        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
    except (ValueError, TypeError):
        return error_response(
            "پارامتر صفحه‌بندی نامعتبر است",
            status_code=400
        )

    try:
        queryset = User.objects.all()

        # -----------------------------------------
        # Search
        # -----------------------------------------

        search = params.get("search")

        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(mobile__icontains=search) |
                Q(referral_code__icontains=search) |
                Q(relation_profile__national_code__icontains=search) |
                Q(relation_profile__job_title__icontains=search) |
                Q(relation_profile__company_name__icontains=search)
            )

        # -----------------------------------------
        # Exact Filters
        # -----------------------------------------

        exact_filters = {
            "nature": "nature",
            "is_active": "is_active",
            "is_mobile_verified": "is_mobile_verified",
            "province_id": "relation_profile__province_id",
            "city_id": "relation_profile__city_id",
            "referral_code": "referral_code",
            "mobile": "mobile",
        }

        boolean_fields = {
            "is_active",
            "is_staff",
            "is_superuser",
            "is_mobile_verified",
        }

        for param, field in exact_filters.items():
            value = params.get(param)

            if value is None or value == "":
                continue

            if param in boolean_fields:
                if value.lower() not in ("true", "false", "1", "0"):
                    return error_response(
                        f"مقدار فیلتر {param} نامعتبر است",
                        status_code=400
                    )

                value = value.lower() in ("true", "1")

            queryset = queryset.filter(**{field: value})

        # -----------------------------------------
        # Text Filters
        # -----------------------------------------

        text_filters = {
            "firstname": "first_name",
            "lastname": "last_name",
            "job_title": "relation_profile__job_title",
            "company_name": "relation_profile__company_name",
            "national_code": "relation_profile__national_code",
        }

        for param, field in text_filters.items():
            value = params.get(param)

            if value:
                queryset = queryset.filter(
                    **{f"{field}__icontains": value}
                )

        # -----------------------------------------
        # Birth Date Filters
        # -----------------------------------------

        for param, lookup in (
            ("birth_date_from", "gte"),
            ("birth_date_to", "lte"),
        ):
            value = params.get(param)

            if value:
                date_value = parse_date(value)

                if not date_value:
                    return error_response(
                        f"تاریخ {param} نامعتبر است",
                        status_code=400
                    )

                queryset = queryset.filter(
                    **{
                        f"relation_profile__birth_date__{lookup}":
                            date_value
                    }
                )

        # -----------------------------------------
        # Join Date Filters
        # -----------------------------------------

        for param, lookup in (
            ("joined_from", "date__gte"),
            ("joined_to", "date__lte"),
        ):
            value = params.get(param)

            if value:
                date_value = parse_date(value)

                if not date_value:
                    return error_response(
                        f"تاریخ {param} نامعتبر است",
                        status_code=400
                    )

                queryset = queryset.filter(
                    **{
                        f"date_joined__{lookup}": date_value
                    }
                )

        # -----------------------------------------
        # Ordering
        # -----------------------------------------

        ordering_fields = {
            "id",
            "first_name",
            "last_name",
            "mobile",
            "date_joined",
            "last_login",
            "nature",
        }

        ordering = params.get("ordering", "-date_joined")

        if ordering.lstrip("-") not in ordering_fields:
            return error_response(
                "فیلد مرتب‌سازی نامعتبر است",
                status_code=400
            )

        queryset = queryset.order_by(ordering, "id")

        # -----------------------------------------
        # Async Count
        # -----------------------------------------

        total = await queryset.acount()

        total_pages = (total + page_size - 1) // page_size

        offset = (page - 1) * page_size

        # -----------------------------------------
        # Async Pagination
        # -----------------------------------------

        user_ids = []

        async for user_id in queryset.values_list(
            "id",
            flat=True
        )[offset:offset + page_size]:

            user_ids.append(user_id)

        # -----------------------------------------
        # Full Information
        # -----------------------------------------

        users_data = await asyncio.gather(
            *[
                _get_full_information(user_id)
                for user_id in user_ids
            ]
        )

        return success_response(
            "لیست کاربران با موفقیت دریافت شد",
            {
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total": total,
                    "total_pages": total_pages,
                    "has_next": page < total_pages,
                    "has_previous": page > 1,
                },
                "filters": dict(params),
                "users": users_data,
            }
        )

    except Exception:
        logger.exception("get_users failed")

        return error_response(
            "خطا در دریافت لیست کاربران"
        )

