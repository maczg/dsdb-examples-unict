from fastapi import FastAPI, HTTPException

app = FastAPI(title="catalogue")

events = {1: {"title": "Etna Rock Night", "capacity": 100}}   # in the memory of the process

@app.get("/events/{event_id}")                # a route: GET on one event
def get_event(event_id: int):                 # event_id comes from the path
    if event_id not in events:
        raise HTTPException(status_code=404, detail="event not found")
    return events[event_id]                   # a dictionary, sent back as JSON
