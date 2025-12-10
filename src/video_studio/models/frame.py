from pydantic import BaseModel, Field
import datetime


class Frame(BaseModel):
    id: str
    path: str
    number: int
    time: datetime.timedelta | None = None


class FrameInsight(BaseModel):
    id: int
    detections: list[dict]
