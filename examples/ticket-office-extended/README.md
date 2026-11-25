# Ticket Office, Extended

The two services of [`ticket-office`](../ticket-office), catalogue and booking,
as extended in the lecture *Failing Calls and Connections to the Database* of
the course *Distributed and Big Data* (LM-32, University of Catania). Booking
retries its call to catalogue, and recognises a request that its client sends
again. Each service is split into modules, one for each responsibility.

| Service   | Port | Database       | Routes                                                                                                         |
|-----------|------|----------------|----------------------------------------------------------------------------------------------------------------|
| catalogue | 8001 | `catalogue.db` | `POST /events`, `GET /events`, `GET /events/{event_id}`, `PUT /events/{event_id}`, `DELETE /events/{event_id}` |
| booking   | 8002 | `booking.db`   | `POST /bookings`, `GET /bookings`                                                                              |

## What Changes from ticket-office

|                       | `ticket-office`                                      | `ticket-office-extended`                                                                                                                                                              |
|-----------------------|------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Layout**            | one file for each service, `app/main.py`             | configuration, database, tables, schemas and routes in separate modules                                                                                                               |
| **Call to catalogue** | one attempt                                          | up to three attempts, with a pause that grows after each failure; a refused connection, a timeout and a connection closed without an answer are all failures (`httpx.TransportError`) |
| **Repeated request**  | a second `POST /bookings` for the same seat gets 409 | a request with a known `Idempotency-Key` gets back the booking it made, with 201                                                                                                      |
| **Table `bookings`**  | `event_id`, `seat`, `email`                          | one more column, `request_key`, unique                                                                                                                                                |
| **Lost reply**        |                                                      | `REPLY_DELAY` makes a service answer a POST late, for the experiment below                                                                                                            |

The routes, the answers and the rules of the ticket office are the same.

## Prerequisites

Python 3.11 or later and `curl`. No container and no cluster are needed: each
service creates its SQLite file when it starts.

## Run the Services

Each service has its own folder and environment, and runs in its own terminal,
from its own folder.

First terminal, from this folder:

```bash
cd catalogue
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 8001   # creates catalogue.db with the table events
```

Second terminal, from this folder:

```bash
cd booking
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 8002   # creates booking.db with the table bookings
```

`create_all` never changes an existing table: a `booking.db` left by
`ticket-office` has no column `request_key`. Start booking with a new
`booking.db`.

From a third terminal, publish an event, as in `ticket-office`:

```bash
curl -X POST localhost:8001/events -H 'content-type: application/json' \
  -d '{"title": "Etna Rock Night", "venue": "Teatro Metropolitan", "starts_at": "2030-11-14T21:00:00", "capacity": 100}'
```

## Try the Retries

Book a seat with `-w`, which prints the status and the time of the answer:

```bash
curl -w ' %{http_code} %{time_total}s\n' -X POST localhost:8002/bookings \
  -H 'content-type: application/json' \
  -d '{"event_id": 1, "seat": 7, "email": "ada@example.org"}'
```

Repeat it on another seat in each state of catalogue:

| Catalogue                   | How                                          | Answer of booking                                                            |
|-----------------------------|----------------------------------------------|------------------------------------------------------------------------------|
| Running                     |                                              | 201 at once                                                                  |
| Stopped                     | Ctrl+C in its terminal                       | 503 after about 1.5 s: three refused connections, with pauses of 0.5 and 1 s |
| Suspended                   | Ctrl+Z in its terminal, `fg` to resume it    | 503 after about 7.5 s: three timeouts of 2 s, with the same pauses           |
| Resumed within the attempts | Ctrl+Z, book, then `fg` within a few seconds | 201, later; booking needs no restart                                         |

`CATALOGUE_ATTEMPTS=1` gives one attempt, as in `ticket-office`:

```bash
CATALOGUE_ATTEMPTS=1 uvicorn app.main:app --port 8002
```

## Try the Idempotency Key

Send the same booking twice with the same key. Both answers are 201, with the
same booking, and one booking is stored:

```bash
curl -X POST localhost:8002/bookings -H 'content-type: application/json' \
  -H 'Idempotency-Key: 6f1c2a4e-0d3b-4f8a-9b7e-1a2b3c4d5e6f' \
  -d '{"event_id": 1, "seat": 8, "email": "ada@example.org"}'
```

With another key, or with no key, the same seat gets 409: it is a different
request for a seat that is already booked.

## Try a Lost Reply

`clients/retry_post.py` sends a POST with a timeout of 1 s, and sends it again
if no answer arrives. It needs httpx: run it with the environment of booking
active, from the folder `clients`.

Start booking again with a reply that leaves after 3 s, so that the client
gives up before it arrives:

```bash
REPLY_DELAY=3 uvicorn app.main:app --port 8002
```

Then, from the folder `clients`:

```bash
python retry_post.py bookings 10          # attempt 2 gets 409: the booking of attempt 1 was stored
python retry_post.py bookings 11 --key    # attempt 2 gets 201 and the booking of attempt 1
curl localhost:8002/bookings              # one booking for seat 10, one for seat 11
```

With `REPLY_DELAY=3` on catalogue, `python retry_post.py events` gets no answer
twice, and stores two identical events: `POST /events` has no key.

## Answers

Catalogue answers as in `ticket-office`. Booking, on `POST /bookings`:

| Case                                                          | Answer                                          |
|---------------------------------------------------------------|-------------------------------------------------|
| The seat is booked                                            | 201 Created                                     |
| A request with a known `Idempotency-Key`                      | 201 Created, with the booking that request made |
| The seat is already booked                                    | 409 Conflict                                    |
| The event does not exist in catalogue                         | 404 Not Found                                   |
| The seat is not positive, or beyond the capacity of the event | 422 Unprocessable Entity                        |
| Catalogue does not answer after every attempt                 | 503 Service Unavailable                         |

## Configuration

Catalogue:

| Variable       | Default                    | Meaning                                                                                                    |
|----------------|----------------------------|------------------------------------------------------------------------------------------------------------|
| `DATABASE_URL` | `sqlite:///./catalogue.db` | Database of the service                                                                                    |
| `REPLY_DELAY`  | `0`                        | Seconds catalogue waits after the commit before it answers a POST; only for the experiment of a lost reply |

Booking:

| Variable             | Default                  | Meaning                                                                                                  |
|----------------------|--------------------------|----------------------------------------------------------------------------------------------------------|
| `DATABASE_URL`       | `sqlite:///./booking.db` | Database of the service                                                                                  |
| `CATALOGUE_URL`      | `http://127.0.0.1:8001`  | End point of catalogue                                                                                   |
| `CATALOGUE_TIMEOUT`  | `2`                      | Seconds booking waits for each attempt                                                                   |
| `CATALOGUE_ATTEMPTS` | `3`                      | Attempts for each call to catalogue                                                                      |
| `PAUSE`              | `0.5`                    | Seconds before the second attempt; the pause grows by the same amount after each failure                 |
| `REPLY_DELAY`        | `0`                      | Seconds booking waits after the commit before it answers a POST; only for the experiment of a lost reply |

Every variable is read once, in `app/config.py`, when the service starts.

## Layout

```text
ticket-office-extended/
├── .gitignore
├── README.md
├── catalogue/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py      # the environment variables
│   │   ├── db.py          # engine, sessions, the base of the tables
│   │   ├── models.py      # the table events
│   │   ├── schemas.py     # EventIn, EventOut
│   │   └── main.py        # the app and the routes
│   └── requirements.txt
├── booking/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py      # the environment variables
│   │   ├── db.py          # engine, sessions, the base of the tables
│   │   ├── models.py      # the table bookings
│   │   ├── schemas.py     # BookingIn, BookingOut
│   │   ├── catalogue.py   # get_event: the call to catalogue, with retries
│   │   └── main.py        # the app and the routes
│   └── requirements.txt
└── clients/
    └── retry_post.py      # a POST sent again when no answer arrives
```
