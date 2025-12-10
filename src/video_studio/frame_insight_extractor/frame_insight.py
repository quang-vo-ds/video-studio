from pydantic import BaseModel


class FrameInsight(BaseModel):
    frame_id: int
    insight: str
    confidence: float
    timestamp: int
    duration: int
    source: str
    type: str
    sub_type: str
    source_id: str
    source_type: str
    source_name: str
