import time

from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalogue import get_event
from app.config import REPLY_DELAY
from app.db import Base, engine, get_session
from app.models import Booking
from app.schemas import BookingIn, BookingOut

Base.metadata.create_all(engine)        # creates the missing tables when the service starts

app = FastAPI(title="booking")


def find_by_key(session: Session, key: str | None) -> Booking | None:
    if key is None:
        return None
    return session.scalars(select(Booking).where(Booking.request_key == key)).first()


@app.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(data: BookingIn, session: Session = Depends(get_session),
                   idempotency_key: str | None = Header(default=None)):  # 1. read the header
    done = find_by_key(session, idempotency_key)   # 2. a SELECT on the key, before anything else
    if done is not None:                           # a known key: a repeated request
        return done                                # 3. the booking of the first attempt
    session.close()                                # the read is over: no connection during the call
    event = get_event(data.event_id)               # a new key: the checks, as before
    if event is None:
        raise HTTPException(status_code=404, detail="unknown event")
    if data.seat > event["capacity"]:
        raise HTTPException(status_code=422, detail="no such seat")
    booking = Booking(**data.model_dump(), request_key=idempotency_key)
    session.add(booking)
    try:
        session.commit()                           # 4. key and booking in one transaction
    except IntegrityError:                         # a unique constraint refused the row
        session.rollback()
        done = find_by_key(session, idempotency_key)
        if done is not None:                       # the same request, committed meanwhile
            return done
        raise HTTPException(status_code=409, detail="seat already booked")
    time.sleep(REPLY_DELAY)                        # only for the demo: the reply leaves late
    return booking


@app.get("/bookings", response_model=list[BookingOut])
def list_bookings(session: Session = Depends(get_session)):
    return session.scalars(select(Booking).order_by(Booking.id)).all()
