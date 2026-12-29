from channels.db import database_sync_to_async
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from applications.learn.models import Learn, LearnCategory
from applications.user.models import User
from fastapi_core.conf.response import error_response, success_response
from fastapi_core.views.user.helper import get_current_user


router = APIRouter()


def _published_videos(nature):
    return (Learn.published_for(nature).select_related("category")
            .only("id", "title", "video", "category_id", "category__title"))


def _serialize_video(video):
    return {
        "id": video.pk,
        "title": video.title,
        "video": video.video.url,
        "category": {"id": video.category_id, "title": video.category.title},
    }


def _list_response(items):
    return JSONResponse({"status": "Success", "message": "", "data": items, "help_data": {}})


@router.get("/categories/")
async def list_categories(user: User = Depends(get_current_user)):
    categories = await database_sync_to_async(list)(
        LearnCategory.objects.filter(pk__in=Learn.published_for(user.nature).order_by().values("category_id")).values("id", "title")
    )
    return _list_response(categories)


@router.get("/list/")
async def list_learns(
    category_id: int | None = Query(default=None, gt=0),
    user: User = Depends(get_current_user),
):
    return _list_response(await _get_learns(user.nature, category_id))


@database_sync_to_async
def _get_learns(nature, category_id=None):
    queryset = _published_videos(nature)
    if category_id is not None:
        queryset = queryset.filter(category_id=category_id)
    return [_serialize_video(video) for video in queryset]


@router.get("/{learn_id}/")
async def get_learn_detail(learn_id: int, user: User = Depends(get_current_user)):
    video = await _get_one(learn_id, user.nature)
    if video is None:
        return error_response("ویدیو یافت نشد", status_code=404)
    return success_response("جزئیات ویدیو", video)


@database_sync_to_async
def _get_one(learn_id, nature):
    video = _published_videos(nature).filter(pk=learn_id).first()
    return _serialize_video(video) if video else None
