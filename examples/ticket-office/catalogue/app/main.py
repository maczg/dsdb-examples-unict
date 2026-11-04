import os
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

# the database: where, how to connect, one session per request

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./catalogue.db")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class Event(Base):                      # the table events, as a class
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    venue: Mapped[str]
    starts_at: Mapped[datetime]
    capacity: Mapped[int]


Base.metadata.create_all(engine)        # creates the missing tables when the service starts


def get_session():
    with SessionLocal() as session:
        yield session


# the API: what a client sends and receives

class EventIn(BaseModel):
    title: str
    venue: str
    starts_at: datetime
    capacity: int = Field(gt=0)


class EventOut(EventIn):
    id: int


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
