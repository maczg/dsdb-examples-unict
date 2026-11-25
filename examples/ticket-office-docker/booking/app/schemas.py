from pydantic import BaseModel, Field

# the API: what a client sends and receives


class BookingIn(BaseModel):            # what a client sends to book a seat
    event_id: int                      # an event of catalogue
    seat: int = Field(gt=0)
    email: str


class BookingOut(BookingIn):           # what booking sends back
    id: int                            # assigned by booking
