import logging

from asgiref.sync import sync_to_async
from fastapi import APIRouter, Depends

from applications.review.services import survey_state, submit_survey
from applications.user.models import User
from fastapi_core.conf.dependencyRequest import DependencyDataRequest
from fastapi_core.conf.response import error_response, success_response
from fastapi_core.views.user.helper import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/topics/")
@router.get("/questions/")
async def get_survey(user: User = Depends(get_current_user)):
    return success_response("وضعیت نظرسنجی", await sync_to_async(survey_state)(user.pk))


@router.post("/submit/")
async def submit(form: dict = Depends(DependencyDataRequest), user: User = Depends(get_current_user)):
    try:
        result = await sync_to_async(submit_survey)(user.pk, form.get("topic_id"), form.get("answers"), form.get("feedback"))
        return success_response("پاسخ‌های نظرسنجی ثبت شد", result)
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except Exception:
        logger.exception("Survey submission failed for user %s", user.pk)
        return error_response("ثبت نظرسنجی انجام نشد. دوباره تلاش کنید.", status_code=500)
