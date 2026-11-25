from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Event(Base):                      # the table events, as a class
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    venue: Mapped[str]
    starts_at: Mapped[datetime]
    capacity: Mapped[int]
