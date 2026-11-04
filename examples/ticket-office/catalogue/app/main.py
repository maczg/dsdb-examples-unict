from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


class EventIn(BaseModel):
    title: str
    venue: str
    starts_at: datetime
    capacity: int = Field(gt=0)


class EventOut(EventIn):
    id: int


app = FastAPI(title="catalogue")

events: dict[int, EventOut] = {}          # in the memory of the process


def check_not_in_the_past(data: EventIn) -> None:
    # a rule of the ticket office: an event is published before it starts
    if data.starts_at < datetime.now(data.starts_at.tzinfo):
        raise HTTPException(status_code=422, detail="event in the past")


@app.post("/events", response_model=EventOut, status_code=201)
def create_event(data: EventIn):
    check_not_in_the_past(data)               # a rule of the ticket office
    event = EventOut(id=max(events, default=0) + 1, **data.model_dump())
    events[event.id] = event
    return event


@app.get("/events", response_model=list[EventOut])
def list_events():
    return list(events.values())


@app.get("/events/{event_id}", response_model=EventOut)
def get_event(event_id: int):
    if event_id not in events:
        raise HTTPException(status_code=404, detail="event not found")
    return events[event_id]


@app.put("/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, data: EventIn):
    if event_id not in events:
        raise HTTPException(status_code=404, detail="event not found")
    check_not_in_the_past(data)
    events[event_id] = EventOut(id=event_id, **data.model_dump())
    return events[event_id]


@app.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int):
    if events.pop(event_id, None) is None:
        raise HTTPException(status_code=404, detail="event not found")
