from pydantic import BaseModel, Field
import datetime


class Audio(BaseModel):
    id: str
    path: str
    duration: datetime.timedelta | None = Field(default=None)
