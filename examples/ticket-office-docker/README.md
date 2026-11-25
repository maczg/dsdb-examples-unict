# Ticket Office in Docker

The services of [`ticket-office-extended`](../ticket-office-extended), catalogue
and booking, in containers, as in the lectures *Working with Containers* and
*Volumes, Networks and Compose* of the course *Distributed and Big Data*
(LM-32, University of Catania). Each service has a Dockerfile, and one compose
file starts both of them, each with its own PostgreSQL instance.

| Service | Image | Port on the host | Networks | Volume |
| --- | --- | --- | --- | --- |
| catalogue | `catalogue:1.1`, built from `catalogue/` | 8001 | `default`, `catalogue-db` | |
| booking | `booking:1.1`, built from `booking/` | 8002 | `default`, `booking-db` | |
| db-catalogue | `postgres:17` | none | `catalogue-db` | `catalogue-data` |
| db-booking | `postgres:17` | none | `booking-db` | `booking-data` |

## What Changes from ticket-office-extended

The code of the services is the same, file by file. What is added:

- **The driver**: `requirements.txt` has one more line,
  `psycopg[binary]==3.3.9`, so that SQLAlchemy can reach PostgreSQL.
- **A Dockerfile and a `.dockerignore`** in the folder of each service.
- **`compose.yaml`**, with the four services, their networks and volumes, and
  `.env.example` for the password.

Only the configuration changes: `compose.yaml` sets `DATABASE_URL` and
`CATALOGUE_URL`, which the services already read from the environment.

## Prerequisites

Docker Engine with the Compose plugin, or Docker Desktop, and `curl`. No Python
on the host, and no cluster. The first build pulls `python:3.11-slim` and the
packages of `requirements.txt`; the first start pulls `postgres:17`.

## The Images

The Dockerfile of catalogue:

```dockerfile
# The base image: Debian with Python 3.11
FROM python:3.11-slim

# The directory where the next instructions and the service run
WORKDIR /app

# The list of packages, then the packages
COPY requirements.txt .
RUN pip install -r requirements.txt

# The code of the service
COPY app/ app/

# The process that the container starts
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

The list of packages is copied and installed before the code, so a change in
the code reuses the cached layer of the packages, and only a change in
`requirements.txt` installs them again. `CMD` is in the exec form: uvicorn is
the first process of the container, and receives the signal of `docker stop`.
`--host 0.0.0.0` makes uvicorn listen on every interface of the container, not
only on its loopback, which neither another container nor a published port can
reach. `.dockerignore` keeps the virtual environment and the SQLite file of
a local run out of the build context. The Dockerfile of booking differs only in
the port, 8002.

An image can be built alone, from this folder:

```bash
docker build -t catalogue:1.1 catalogue/
docker history catalogue:1.1        # the layers, the newest first
```

## Run the Ticket Office

From this folder:

```bash
cp .env.example .env               # then choose a password in .env
docker compose up -d --build       # builds catalogue:1.1 and booking:1.1, then starts four containers
docker compose ps                  # db-catalogue and db-booking: Up (healthy)
```

Right after `up`, wait a second before the first request: uvicorn may not be
listening yet.

What `compose.yaml` sets up:

- **Volumes**: each database keeps its data in a named volume,
  `ticket-office_catalogue-data` and `ticket-office_booking-data`, so the data
  outlives the containers.
- **Health checks**: catalogue and booking start only when the health check of
  their database passes. `depends_on` alone would wait until the container of
  the database is started, not until PostgreSQL accepts connections.
- **Networks**: catalogue and booking share the network `default`, where booking
  calls catalogue by its service name, `http://catalogue:8001`. Each database is
  on a network of its own with its service only, so booking cannot reach
  `db-catalogue`.
- **Ports**: only catalogue and booking publish a port of the host. The
  databases are reached only inside the project.
- **Password**: it comes from `.env`, which is not committed. Without it,
  Compose stops before it creates anything, with `required variable
  POSTGRES_PASSWORD is missing a value`.
- **Restart**: `restart: on-failure` starts a service again if its process exits
  with an error, as it does when `create_all` cannot reach the database while
  the service starts.

## Try the Services

From another terminal, publish an event and book seat 7 twice. The answers are
201, then 409:

```bash
curl -X POST localhost:8001/events -H 'content-type: application/json' \
  -d '{"title": "Etna Rock Night", "venue": "Teatro Metropolitan", "starts_at": "2030-11-14T21:00:00", "capacity": 100}'
curl -i -X POST localhost:8002/bookings -H 'content-type: application/json' \
  -d '{"event_id": 1, "seat": 7, "email": "ada@example.org"}'
```

Book seat 8 twice with the same `Idempotency-Key`. Both answers are 201, with
the same booking:

```bash
curl -X POST localhost:8002/bookings -H 'content-type: application/json' \
  -H 'Idempotency-Key: 6f1c2a4e-0d3b-4f8a-9b7e-1a2b3c4d5e6f' \
  -d '{"event_id": 1, "seat": 8, "email": "ada@example.org"}'
```

Booking retries its call to catalogue, as in `ticket-office-extended`. Change
the state of catalogue, then book another seat with `curl -w ' %{http_code}
%{time_total}s\n'`:

| Catalogue | Command | Answer of booking |
| --- | --- | --- |
| Stopped | `docker compose stop catalogue` | 503 after about 1.5 s: three failed attempts, with pauses of 0.5 and 1 s |
| Paused | `docker compose pause catalogue` | 503 after about 7.5 s: three timeouts of 2 s, with the same pauses |
| Running again | `docker compose start catalogue`, or `unpause` | 201 at once |

## The Life of the Project

```bash
docker compose logs booking        # the log of one service
docker compose exec db-booking psql -U ticket -d booking -c 'SELECT id, seat, request_key FROM bookings'
docker compose down                # removes the containers and the networks; the volumes stay
docker compose up -d               # the events and the bookings are still there
docker compose down -v             # removes the volumes too: the data is gone
```

`up` builds an image only when it does not find it. After a change to the code,
`docker compose up -d --build` builds it again.

PostgreSQL reads `POSTGRES_PASSWORD` only when its volume is empty. After a
change of the password in `.env`, run `docker compose down -v` before the next
`up`.

`create_all` creates the missing tables when a service starts, and never changes
an existing one: after a change to a table class, remove the volumes with
`docker compose down -v`.

## Configuration

The values set by `compose.yaml`:

| Variable | Service | Value |
| --- | --- | --- |
| `DATABASE_URL` | catalogue | `postgresql+psycopg://ticket:${POSTGRES_PASSWORD}@db-catalogue:5432/catalogue` |
| `DATABASE_URL` | booking | `postgresql+psycopg://ticket:${POSTGRES_PASSWORD}@db-booking:5432/booking` |
| `CATALOGUE_URL` | booking | `http://catalogue:8001` |
| `POSTGRES_USER`, `POSTGRES_DB` | db-catalogue, db-booking | `ticket`, and the name of the database |
| `POSTGRES_PASSWORD` | db-catalogue, db-booking | from `.env` |

Compose replaces `${POSTGRES_PASSWORD}` with the value in `.env` before it
creates the containers; `docker compose config` shows the result. The other
variables of booking, `CATALOGUE_TIMEOUT`, `CATALOGUE_ATTEMPTS`, `PAUSE` and
`REPLY_DELAY`, keep the defaults of
[`ticket-office-extended`](../ticket-office-extended#configuration); to change
one, add it under `environment` and run `docker compose up -d` again.

## Layout

```text
ticket-office-docker/
├── .env.example
├── .gitignore
├── README.md
├── compose.yaml
├── catalogue/
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── app/              # the modules of ticket-office-extended
│   └── requirements.txt
└── booking/
    ├── .dockerignore
    ├── Dockerfile
    ├── app/              # the modules of ticket-office-extended
    └── requirements.txt
```
