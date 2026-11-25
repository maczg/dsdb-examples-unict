"""Send a POST with a timeout, and send it again if no answer arrives in time.

    python retry_post.py events              # publish an event
    python retry_post.py bookings 7          # book seat 7 of event 1
    python retry_post.py bookings 8 --key    # book seat 8, with an Idempotency-Key
"""
import sys
import uuid

import httpx

TIMEOUT = 1.0                          # seconds the client waits for each answer
ATTEMPTS = 2

EVENT = {"title": "Etna Rock Night", "venue": "Teatro Metropolitan",
         "starts_at": "2030-11-14T21:00:00", "capacity": 100}

resource = sys.argv[1]                 # events or bookings
if resource == "events":
    url, body = "http://127.0.0.1:8001/events", EVENT
else:
    seat = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 7
    url, body = "http://127.0.0.1:8002/bookings", {"event_id": 1, "seat": seat,
                                                   "email": "ada@example.org"}

headers = {}
if "--key" in sys.argv:
    headers["Idempotency-Key"] = str(uuid.uuid4())   # one key, the same for every attempt

for attempt in range(1, ATTEMPTS + 1):
    try:
        response = httpx.post(url, json=body, headers=headers, timeout=TIMEOUT)
    except httpx.TimeoutException:
        print(f"attempt {attempt}: no answer within {TIMEOUT} s")
        continue                       # no answer: send the same request again
    print(f"attempt {attempt}: {response.status_code} {response.text}")
    break
