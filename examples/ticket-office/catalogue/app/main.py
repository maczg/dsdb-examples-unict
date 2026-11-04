from fastapi import Depends, FastAPI, HTTPException

app = FastAPI(title="catalogue")

EVENTS = {1: {"title": "Etna Rock Night", "capacity": 100}}

def get_events() -> dict:                     # a dependency: it provides the events
    return EVENTS

@app.get("/events/{event_id}")
def get_event(event_id: int, events: dict = Depends(get_events)):
    if event_id not in events:
        raise HTTPException(status_code=404, detail="event not found")
    return events[event_id]
