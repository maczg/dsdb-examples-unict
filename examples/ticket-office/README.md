# Ticket Office

Two services of a ticket office, catalogue and booking, written and run during
the lecture *Building a Service* of the course *Distributed and Big Data*
(LM-32, University of Catania). It is teaching material, and
[Known Limits](#known-limits) lists what it leaves out.

Catalogue publishes events through a CRUD interface. Booking sells the seats of
those events, and asks catalogue about the event before it stores a booking.
They run as two processes, each with its own environment and its own SQLite
database, and booking reaches the events only through the HTTP call.

| Service | Port | Database | Routes |
| --- | --- | --- | --- |
| catalogue | 8001 | `catalogue.db` | `POST /events`, `GET /events`, `GET /events/{event_id}`, `PUT /events/{event_id}`, `DELETE /events/{event_id}` |
| booking | 8002 | `booking.db` | `POST /bookings`, `GET /bookings` |

## Prerequisites

Python 3.11 or later and `curl`. No container and no cluster are needed: each
service creates its SQLite file when it starts.

## Run the Services

Each service has its own folder and environment, and runs in its own terminal.
Start each one from its own folder, since the default path of its database is
relative to the current directory.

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

## Try the Services

From a third terminal, publish an event and read it:

```bash
curl -X POST localhost:8001/events -H 'content-type: application/json' \
  -d '{"title": "Etna Rock Night", "venue": "Teatro Metropolitan", "starts_at": "2030-11-14T21:00:00", "capacity": 100}'
curl localhost:8001/events/1
```

Book seat 7 of that event. The answer is 201:

```bash
curl -i -X POST localhost:8002/bookings -H 'content-type: application/json' \
  -d '{"event_id": 1, "seat": 7, "email": "ada@example.org"}'
```

Send the same request again. The answer is 409, from the unique constraint on
`(event_id, seat)`.

Stop catalogue with Ctrl+C, then book another seat. The answer is 503, since
booking cannot reach catalogue:

```bash
curl -i -X POST localhost:8002/bookings -H 'content-type: application/json' \
  -d '{"event_id": 1, "seat": 8, "email": "ada@example.org"}'
```

Each service describes its interface at `/docs`:
`http://127.0.0.1:8001/docs` and `http://127.0.0.1:8002/docs`. On Windows
PowerShell, type `curl.exe`, or use these pages.

## Answers

Catalogue:

| Case | Answer |
| --- | --- |
| The event is created | 201 Created |
| The event is read or updated | 200 OK |
| The event is deleted | 204 No Content |
| The event does not exist | 404 Not Found |
| The event starts in the past, its capacity is not positive, or the request is malformed | 422 Unprocessable Entity |

Booking, on `POST /bookings`:

| Case | Answer |
| --- | --- |
| The seat is booked | 201 Created |
| The seat is already booked | 409 Conflict |
| The event does not exist in catalogue | 404 Not Found |
| The seat is not positive, or beyond the capacity of the event | 422 Unprocessable Entity |
| Catalogue does not answer in time, or cannot be reached | 503 Service Unavailable |

## Configuration

The services read their configuration from the environment:

| Variable | Service | Default | Meaning |
| --- | --- | --- | --- |
| `DATABASE_URL` | catalogue | `sqlite:///./catalogue.db` | Database of the service |
| `DATABASE_URL` | booking | `sqlite:///./booking.db` | Database of the service |
| `CATALOGUE_URL` | booking | `http://127.0.0.1:8001` | End point of catalogue |
| `CATALOGUE_TIMEOUT` | booking | `2` | Seconds booking waits for catalogue |

The port of a service is chosen when uvicorn starts. If catalogue runs on
another port, booking has to be told:

```bash
CATALOGUE_URL=http://127.0.0.1:9001 uvicorn app.main:app --port 8002
```

`create_all` creates the missing tables and never changes an existing one: after
a change to a table class, delete the `.db` file of that service.

To see the SQL sent to the database, pass `echo=True` to `create_engine` in
`app/main.py`.

## Layout

```text
ticket-office/
├── .gitignore
├── README.md
├── catalogue/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   └── requirements.txt
└── booking/
    ├── app/
    │   ├── __init__.py
    │   └── main.py
    └── requirements.txt
```

Each service is one file, `app/main.py`: the database, the API, and the rules of
the ticket office inside the routes.

## Known Limits

This code is not production ready: it is written for demonstration, and it stays
close to the lecture.

- **SQLite**: the lab uses it for demonstration, to introduce the ORM with no
  dependency on an external service. A database is one file on the local disk,
  so replicas of a service on other machines cannot share it. Only one writer at
  a time is allowed: concurrent writes wait for each other, and a write that
  waits too long fails with `database is locked`. SQLite has no users or
  permissions of its own, beyond those of the file. A service in production
  would use a client/server database.
- **Time zones**: SQLite stores no offset. A `starts_at` sent as
  `2030-11-14T21:00:00+01:00` comes back as `2030-11-14T21:00:00`.
- **No authentication**: anyone can change the events, and `GET /bookings` lists
  every email. The email is not validated.
- **No foreign key between the services**: the two databases are separate, so
  deleting an event leaves its bookings in `booking.db`.
- **No migrations**: the tables come from `create_all`.
