import datetime

from pydantic import BaseModel, Field


class Object(BaseModel):
    label: str
    bounding_box: list[int]
    confidence: float
    text: str = ""
    track_id: int | None = None


class Frame(BaseModel):
    id: str
    path: str
    number: int
    time: datetime.timedelta | None = None
    objects: list[Object] = Field(default_factory=list)
