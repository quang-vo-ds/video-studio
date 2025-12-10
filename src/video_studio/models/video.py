import datetime

from pydantic import BaseModel, Field


class Video(BaseModel):
    id: str
    path: str
    start_time: datetime.timedelta | None = Field(default=None)
    end_time: datetime.timedelta | None = Field(default=None)
