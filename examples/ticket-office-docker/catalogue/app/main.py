import time
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import REPLY_DELAY
from app.db import Base, engine, get_session
from app.models import Event
from app.schemas import EventIn, EventOut

Base.metadata.create_all(engine)        # creates the missing tables when the service starts

app = FastAPI(title="catalogue")


def check_not_in_the_past(data: EventIn) -> None:
    # a rule of the ticket office: an event is published before it starts
    if data.starts_at < datetime.now(data.starts_at.tzinfo):
        raise HTTPException(status_code=422, detail="event in the past")


@app.post("/events", response_model=EventOut, status_code=201)
def create_event(data: EventIn, session: Session = Depends(get_session)):
    check_not_in_the_past(data)
    event = Event(**data.model_dump())          # a row, from the data of the request
    session.add(event)
    session.commit()                            # an INSERT, in a local transaction
    time.sleep(REPLY_DELAY)                     # only for the demo: the reply leaves late
    return event


@app.get("/events", response_model=list[EventOut])
def list_events(session: Session = Depends(get_session)):
    return session.scalars(select(Event).order_by(Event.id)).all()


@app.get("/events/{event_id}", response_model=EventOut)
def get_event(event_id: int, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)        # SELECT ... WHERE id = ?
    if event is None:
        raise HTTPException(status_code=404, detail="event not found")
    return event


@app.put("/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, data: EventIn, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="event not found")
    check_not_in_the_past(data)
    for name, value in data.model_dump().items():
        setattr(event, name, value)             # an UPDATE, at the commit
    session.commit()
    return event


@app.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="event not found")
    session.delete(event)                       # a DELETE, at the commit
    session.commit()
