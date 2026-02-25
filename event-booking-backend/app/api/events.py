from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.core.database import get_db
from app.models import models, schemas


router=APIRouter(prefix="/events",tags=["events"])

@router.post("/", response_model=schemas.EventResponse)
def create_event(event_in: schemas.EventCreate, db: Session=Depends(get_db)):
    new_event=models.Event(**event_in.model_dump())
    db.add(new_event)
    db.commit()
    db.refresh(new_event) #We refesh because this ensures that the auto-generated fields like id and created_at are populated in the new_event object after it's been added to the database.
    return new_event

@router.get("/", response_model=List[schemas.EventResponse])
def list_events(db: Session=Depends(get_db)):
    events=db.query(models.Event).all()
    return events
    

@router.get("/{event_id}", response_model=schemas.EventResponse)
def get_event(event_id: int, db: Session=Depends(get_db)):
    event=db.query(models.Event).filter(models.Event.id==event_id).first()

    if not event:
        raise HTTPException(
            status_code=404,
            detail=f"Event with id {event_id} not found"
        )
    
    return event
    
@router.get("/{event_id}/availability")
def get_event_availability(event_id: int, db: Session=Depends(get_db)):
    #Fetch the event to see if it exists
    event=db.query(models.Event).filter(models.Event.id==event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail=f"Event not found")
    
    #Calculate sum of confirmed bookings for this event
    booked_seats=db.query(func.sum(models.Booking.no_of_seats_booked))\
        .filter(models.Booking.event_id == event_id)\
        .filter(models.Booking.status == "CONFIRMED")\
        .scalar() or 0
    
    #Calculate remaining seats
    remaining_seats=event.total_seats-booked_seats

    #Can potentially return as a structured response but requires defining a new Pydantic or adding computed fields to the EventResponse schema. For simplicity, returning as a dict for now.
    return {
        "event_id": event_id,
        "event_name": event.event_name,
        "total_seats": event.total_seats,
        "booked_seats": booked_seats,
        "available_seats": max(0, remaining_seats) # max ensures we never show negative numbers
    }
    

@router.post("/{event_id}/cancel")
def canel_event(event_id: int):
    #Have to define what cancellation means:
    #Delet in DB delete bookings etc
    return {"message": f"Event {event_id} has been cancelled"}
