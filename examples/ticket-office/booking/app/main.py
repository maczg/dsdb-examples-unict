import os

import httpx
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import UniqueConstraint, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

# configuration: the database of booking, and where catalogue is

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./booking.db")
CATALOGUE_URL = os.environ.get("CATALOGUE_URL", "http://127.0.0.1:8001")
CATALOGUE_TIMEOUT = float(os.environ.get("CATALOGUE_TIMEOUT", "2"))

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class Booking(Base):                   # the table bookings, as a class
    __tablename__ = "bookings"
    __table_args__ = (UniqueConstraint("event_id", "seat", name="uq_bookings_seat"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int]          # no ForeignKey: events live in catalogue.db
    seat: Mapped[int]
    email: Mapped[str]


Base.metadata.create_all(engine)


def get_session():
    with SessionLocal() as session:
        yield session


class BookingIn(BaseModel):            # what a client sends to book a seat
    event_id: int                      # an event of catalogue
    seat: int = Field(gt=0)
    email: str


class BookingOut(BookingIn):           # what booking sends back
    id: int                            # assigned by booking


app = FastAPI(title="booking")


def get_event(event_id: int) -> dict | None:
    try:
        response = httpx.get(f"{CATALOGUE_URL}/events/{event_id}",
                             timeout=CATALOGUE_TIMEOUT)
    except httpx.TimeoutException:
        raise HTTPException(status_code=503, detail="catalogue did not answer in time")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="catalogue is not reachable")
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()


@app.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(data: BookingIn, session: Session = Depends(get_session)):
    event = get_event(data.event_id)            # ask catalogue: 503 if it does not answer
    if event is None:
        raise HTTPException(status_code=404, detail="unknown event")
    if data.seat > event["capacity"]:
        raise HTTPException(status_code=422, detail="no such seat")
    booking = Booking(**data.model_dump())
    session.add(booking)
    try:
        session.commit()                        # 409 if the seat is booked already
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="seat already booked")
    return booking


@app.get("/bookings", response_model=list[BookingOut])
def list_bookings(session: Session = Depends(get_session)):
    return session.scalars(select(Booking).order_by(Booking.id)).all()
