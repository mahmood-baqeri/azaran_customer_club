from fastapi import APIRouter, Depends
from channels.db import database_sync_to_async

from applications.setting.models import Slider
from applications.user.models import User
from fastapi_core.conf.response import success_response
from fastapi_core.views.user.helper import get_current_user

router = APIRouter()


@database_sync_to_async
def sliders_for_audience(nature):
    audiences = [Slider.Audience.ALL]
    if nature in (User.UserNature.SELLER, User.UserNature.EXECUTIVE):
        audiences.append(nature)
    return list(
        Slider.objects.filter(is_active=True, audience__in=audiences)
        .order_by("position", "id")
        .values("id", "title", "paragraph", "photo", "audience", "destination", "position")
    )


@router.get("/")
async def list_sliders(user: User = Depends(get_current_user)):
    return success_response("All Slider", await sliders_for_audience(user.nature))
