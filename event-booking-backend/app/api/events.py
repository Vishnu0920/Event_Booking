from fastapi import APIRouter

router=APIRouter(prefix="/events",tags=["events"])

@router.post("/")
def create_event():
    return {"message": "Event created"}

@router.get("/")
def list_events():
    return []

@router.get("/{event_id}")
def get_event(event_id: int):
    return {"event_id": event_id}

@router.post("/{event_id}/cancel")
def canel_event(event_id: int):
    #Have to define what cancellation means:
    #Delet in DB delete bookings etc
    return {"message": f"Event {event_id} has been cancelled"}
