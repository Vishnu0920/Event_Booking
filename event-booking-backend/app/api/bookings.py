from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.core.database import get_db
from app.models import models, schemas
# 2. Database Write with Specific Exception Catching
from sqlalchemy.exc import IntegrityError


router=APIRouter(prefix="/bookings", tags=["Bookings"])

@router.post("/", response_model=schemas.BookingResponse)
def book_event(booking_in: schemas.BookingCreate, db: Session=Depends(get_db)):
    #Fetch event to see if it exists
    event=db.query(models.Event).filter(models.Event.id==booking_in.event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail=f"Event not found")
    
    if event.status!="ACTIVE":
        raise HTTPException(status_code=400, detail=f"This event has been CACELLED")
    
    #Calculate already booked seats for the event
    booked_seats = db.query(func.sum(models.Booking.no_of_seats_booked))\
        .filter(models.Booking.event_id == booking_in.event_id)\
        .filter(models.Booking.status == "CONFIRMED")\
        .scalar() or 0  # .scalar() returns the number directly; 'or 0' handles None

    #Check if seats are avaiable for current booking
    if booked_seats+booking_in.no_of_seats_booked>event.total_seats:
        seats_left=event.total_seats-booked_seats
        raise HTTPException(
            status_code=400, 
            detail=f"Not enough seats. Only {seats_left} seats remaining."
        )
    
    #Check if user has already booked this event
    current_user_id=1 #TODO: Get this from auth token later
    existing_booking = db.query(models.Booking).filter(
    models.Booking.user_id == current_user_id,
    models.Booking.event_id == booking_in.event_id,
    models.Booking.status == "CONFIRMED"
).first()
    if existing_booking:
        raise HTTPException(status_code=400, detail=f"You have already booked this event")  
    
    try:
        new_booking=models.Booking(
            user_id=current_user_id,
            event_id=booking_in.event_id,
            no_of_seats_booked=booking_in.no_of_seats_booked,
            status="CONFIRMED"
        )

        db.add(new_booking)
        db.commit()
        db.refresh(new_booking)
        return new_booking
    
    except IntegrityError: #This will catch both unique constraint violation (user already booked) and check constraint violation (seats out of range)
        db.rollback() #Rollback the transaction to maintain DB integrity
        raise HTTPException(status_code=400, detail=f"Booking conflict detected. You may have already booked this event or there is a seat availability issue.")

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Internal server error")
    
        

@router.get("/{user_id}")
def view_user_bookings(user_id: int):
    return {"user_id": user_id, "Bookings": []}

@router.post("/{booking_id}/cancel")
def cancel_booking(booking_id: int):
    return {"message": f"Booking {booking_id} cancelled"}

