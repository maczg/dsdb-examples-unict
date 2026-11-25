import time

import httpx
from fastapi import HTTPException

from app.config import CATALOGUE_ATTEMPTS, CATALOGUE_TIMEOUT, CATALOGUE_URL, PAUSE

# the call to catalogue: the only way booking reaches the events


def get_event(event_id: int) -> dict | None:
    for attempt in range(1, CATALOGUE_ATTEMPTS + 1):        # 2. a fixed number of attempts
        try:
            response = httpx.get(f"{CATALOGUE_URL}/events/{event_id}",
                                 timeout=CATALOGUE_TIMEOUT) # 1. do not wait forever
        except httpx.TransportError:                        # refused, no reply, or cut off
            if attempt == CATALOGUE_ATTEMPTS:               # no attempt left: give up
                raise HTTPException(status_code=503, detail="catalogue unavailable")
            time.sleep(PAUSE * attempt)                     # 3. wait longer after each failure
            continue
        if response.status_code == 404:                     # a reply: nothing to retry
            return None
        response.raise_for_status()
        return response.json()
