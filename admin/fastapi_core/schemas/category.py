# Path: fastapi_core/schemas/category.py

from typing import Optional
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, HttpUrl, validator

from fastapi_core.schemas.base import BaseSchema


class CategorySchema(BaseSchema):
    id: int
    title: str
    photo: Optional[str] = None
    



