from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.core.database import get_db
from app.models import models, schemas
from typing import List
# 2. Database Write with Specific Exception Catching
from sqlalchemy.exc import IntegrityError

#Import the dependency fucntion 
from app.api.deps import get_current_user


router=APIRouter(prefix="/bookings", tags=["Bookings"])

@router.post("/", response_model=schemas.BookingResponse)
def book_event(booking_in: schemas.BookingCreate, 
               db: Session=Depends(get_db), 
               current_user_id: int=Depends(get_current_user)):
   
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
    #current_user_id=1 #TODO: Get this from auth token later
    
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
    
        

@router.get("/me", response_model=dict)
def view_my_bookings(
    skip: int = 0,
    limit: int = 20,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List current user's bookings with pagination support.
    
    Query Parameters:
    - skip: Number of records to skip (default: 0)
    - limit: Number of records to return (default: 20, max: 100)
    
    Requires authentication via JWT token.
    Returns paginated user bookings with metadata.
    """
    
    # Validate and constrain limit
    if limit > 100:
        limit = 100
    if limit < 1:
        limit = 1
    if skip < 0:
        skip = 0
    
    # Get total count of bookings for this user
    total = db.query(models.Booking).filter(models.Booking.user_id == user_id).count()
    
    # If no bookings exist, return empty paginated response
    if total == 0:
        return {
            "data": [],
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": 0,
                "pages": 0,
                "current_page": 1,
                "has_next": False,
                "has_previous": False
            }
        }
    
    # Calculate pagination metadata
    pages = (total + limit - 1) // limit
    current_page = (skip // limit) + 1
    has_previous = skip > 0
    has_next = (skip + limit) < total
    
    # Query user's bookings with pagination
    bookings = db.query(models.Booking)\
        .filter(models.Booking.user_id == user_id)\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    # Convert SQLAlchemy models to Pydantic schemas for proper serialization
    booking_responses = [schemas.BookingResponse.from_orm(booking) for booking in bookings]
    
    return {
        "data": booking_responses,
        "pagination": {
            "skip": skip,
            "limit": limit,
            "total": total,
            "pages": pages,
            "current_page": current_page,
            "has_next": has_next,
            "has_previous": has_previous
        }
    }
    

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.models import models
from app.core.database import get_db
from app.api.deps import get_current_user

@router.patch("/{booking_id}/cancel")
def cancel_booking(
    booking_id: int, 
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user) # 1. Get logged-in user's ID (NOW an integer)
):
    # 2. Fetch the booking from the database
    booking = db.query(models.Booking).filter(models.Booking.booking_id == booking_id).first()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    # 3. Fetch the logged-in user's full details (to check if they are an admin)
    current_user = db.query(models.User).filter(models.User.id == current_user_id).first()
    
    # 3a. CRITICAL: Check if current_user exists in database
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found. Token may be invalid."
        )

    # 4. THE AUTHORIZATION CHECK: Owner OR Admin?
    # If the user is NOT the owner AND the user is NOT an admin -> Block them
    # NOTE: current_user_id is NOW guaranteed to be an integer, matching booking.user_id type
    if booking.user_id != current_user_id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="You are not authorized to cancel this booking. Only the booking owner or an admin can cancel it."
        )

    # 5. Check if it's already cancelled
    if booking.status == "CANCELLED":
        raise HTTPException(status_code=400, detail="Booking is already cancelled.")

    # 6. Execute the cancellation
    try:
        booking.status = "CANCELLED"
        db.commit()
        db.refresh(booking)
        
        return {
            "message": f"Booking {booking_id} has been cancelled successfully.",
            "booking_id": booking_id,
            "cancelled_by": "admin" if current_user.is_admin and booking.user_id != current_user_id else "owner"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/", response_model=dict)
def list_bookings(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    List all bookings with pagination support.
    
    Query Parameters:
    - skip: Number of records to skip (default: 0)
    - limit: Number of records to return (default: 20, max: 100)
    
    Returns paginated bookings with metadata.
    Note: Consider restricting this to admin-only in the future for security.
    """
    
    # Validate and constrain limit
    if limit > 100:
        limit = 100
    if limit < 1:
        limit = 1
    if skip < 0:
        skip = 0
    
    # Get total count of bookings
    total = db.query(models.Booking).count()
    
    # If no bookings exist, return empty paginated response
    if total == 0:
        return {
            "data": [],
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": 0,
                "pages": 0,
                "current_page": 1,
                "has_next": False,
                "has_previous": False
            }
        }
    
    # Calculate pagination metadata
    pages = (total + limit - 1) // limit
    current_page = (skip // limit) + 1
    has_previous = skip > 0
    has_next = (skip + limit) < total
    
    # Query all bookings with pagination
    bookings = db.query(models.Booking)\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    # Convert SQLAlchemy models to Pydantic schemas for proper serialization
    booking_responses = [schemas.BookingResponse.from_orm(booking) for booking in bookings]
    
    return {
        "data": booking_responses,
        "pagination": {
            "skip": skip,
            "limit": limit,
            "total": total,
            "pages": pages,
            "current_page": current_page,
            "has_next": has_next,
            "has_previous": has_previous
        }
    }



    
            
            
