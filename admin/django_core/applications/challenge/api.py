from datetime import date

from channels.db import database_sync_to_async
from fastapi import APIRouter, Depends
from pydantic import BaseModel, StrictInt, Field
from typing import Literal

from fastapi_core.conf.response import error_response, success_response
from fastapi_core.views.user.helper import get_current_user

from . import services


router = APIRouter()


class Action(BaseModel):
    day: date
    operation: Literal["start", "play"]
    value: StrictInt | list[StrictInt] | None = Field(default=None)
    challenge_id: StrictInt | None = None


@router.get("/")
async def challenge_status(user=Depends(get_current_user)):
    return success_response("", await database_sync_to_async(services.status)(user))


@router.post("/action/")
async def challenge_action(payload: Action, user=Depends(get_current_user)):
    try:
        await database_sync_to_async(services.action)(
            user, payload.day, payload.operation, payload.value, challenge_id=payload.challenge_id,
        )
    except ValueError as error:
        return error_response(str(error), status_code=400)
    return success_response("", await database_sync_to_async(services.status)(user))
