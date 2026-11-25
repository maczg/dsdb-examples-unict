from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Booking(Base):                   # the table bookings, as a class
    __tablename__ = "bookings"
    __table_args__ = (UniqueConstraint("event_id", "seat", name="uq_bookings_seat"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int]          # no ForeignKey: events live in the database of catalogue
    seat: Mapped[int]
    email: Mapped[str]
    request_key: Mapped[str | None] = mapped_column(unique=True)   # the Idempotency-Key
