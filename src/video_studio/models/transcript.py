import datetime

from pydantic import BaseModel, Field


class Transcript(BaseModel):
    id: str
    text: str = ""
    start_time: datetime.timedelta | None = Field(default=None)
    end_time: datetime.timedelta | None = Field(default=None)
