from datetime import datetime

from pydantic import BaseModel, Field

# the API: what a client sends and receives


class EventIn(BaseModel):
    title: str
    venue: str
    starts_at: datetime
    capacity: int = Field(gt=0)


class EventOut(EventIn):
    id: int
