from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.core.database import get_db
from app.models import models, schemas
from app.api.deps import get_current_admin
from app.core.cache import cache


router=APIRouter(prefix="/events",tags=["events"])

@router.post("/", response_model=schemas.EventResponse)
def create_event(event_in: schemas.EventCreate, db: Session=Depends(get_db)):
    """
    Create a new event.
    
    CACHE INVALIDATION:
    - After creating new event, delete all "events:*" keys from cache
    - Next request to GET /events/ will rebuild cache with new event included
    """
    new_event=models.Event(**event_in.model_dump())
    db.add(new_event)
    db.commit()
    db.refresh(new_event) #We refesh because this ensures that the auto-generated fields like id and created_at are populated in the new_event object after it's been added to the database.
    
    # =========================================================================
    # CACHE INVALIDATION: Delete all event cache entries
    # =========================================================================
    # When a new event is created, all cached event lists become stale
    # because the new event won't appear in the cached results
    # Solution: Delete all "events:*" keys (all pagination pages)
    invalidated_keys = cache.delete_pattern("events:*")
    if invalidated_keys > 0:
        print(f"✅ Cache invalidation: Deleted {invalidated_keys} cached event pages")
    
    return new_event

@router.get("/", response_model=dict)
def list_events(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    List all ACTIVE events with pagination and Redis caching support.
    
    Query Parameters:
    - skip: Number of records to skip (default: 0)
    - limit: Number of records to return (default: 20, max: 100)
    
    CACHING BEHAVIOR:
    - First request (cache MISS): Queries database (~50ms), stores in Redis
    - Subsequent requests (cache HIT): Returns from Redis cache (~1ms)
    - Cache TTL: 30 minutes (automatically expires)
    - Cache Invalidation: Deleted when new events are created/updated
    
    Returns:
        Paginated events with metadata
        Example: {"data": [...], "pagination": {...}}
    """
    
    # Validate and constrain limit (prevent requesting too many records)
    if limit > 100:
        limit = 100
    if limit < 1:
        limit = 1
    if skip < 0:
        skip = 0
    
    # =============================================================================
    # STEP 1: CHECK CACHE (most requests will hit cache within 30 minutes)
    # =============================================================================
    cache_key = f"events:skip:{skip}:limit:{limit}"
    
    cached_result = cache.get_cache(cache_key)
    if cached_result is not None:
        # Cache HIT: Return immediately (50x faster than database)
        return cached_result
    
    # =============================================================================
    # STEP 2: CACHE MISS - Query database
    # =============================================================================
    # Get total count of ACTIVE events
    total = db.query(models.Event).filter(models.Event.status == "ACTIVE").count()
    
    # If no events exist, return empty paginated response
    if total == 0:
        empty_response = {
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
        # Cache empty responses too (prevents repeated empty queries)
        cache.set_cache(cache_key, empty_response, ttl=1800)
        return empty_response
    
    # Calculate pagination metadata
    pages = (total + limit - 1) // limit
    current_page = (skip // limit) + 1
    has_previous = skip > 0
    has_next = (skip + limit) < total
    
    # Query ACTIVE events with pagination
    events = db.query(models.Event)\
        .filter(models.Event.status == "ACTIVE")\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    # Convert SQLAlchemy models to Pydantic schemas for proper serialization
    event_responses = [schemas.EventResponse.from_orm(event) for event in events]
    
    # Prepare response
    response = {
        "data": event_responses,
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
    
    # =============================================================================
    # STEP 3: STORE IN CACHE for 30 minutes (1800 seconds)
    # =============================================================================
    # After this, all requests with same skip/limit will hit cache (50x faster)
    cache.set_cache(cache_key, response, ttl=1800)
    
    return response
    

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
def cancel_event(
    event_id: int, 
    db: Session=Depends(get_db),
    admin_user: models.User = Depends(get_current_admin)
):
    """
    Cancel an event by ID and mark all associated bookings as cancelled.
    ADMIN-ONLY ENDPOINT: Requires valid JWT token with admin privileges.
    
    CACHE INVALIDATION:
    - After cancelling event, delete all "events:*" keys from cache
    - Cancelled event will no longer appear in GET /events/ results
    - Next request will rebuild cache without the cancelled event
    
    The admin_user parameter ensures this endpoint can only be accessed by 
    authenticated users with is_admin=True.
    """
    
    # At this point, we KNOW the user is authenticated and is an admin
    # Fetch the event to check if it exists
    event=db.query(models.Event).filter(models.Event.id==event_id).first()
    
    # Check if event exists
    if not event:
        raise HTTPException(status_code=404, detail=f"Event with id {event_id} doesn't exist!")
    
    # Check if event is already cancelled
    if event.status=="CANCELLED":
        raise HTTPException(status_code=400, detail=f"Event is already cancelled!")
    
    try:
        # Update the event status to CANCELLED
        event.status="CANCELLED"
        
        # Fetch all bookings associated with this event and mark them as CANCELLED
        bookings=db.query(models.Booking).filter(
            models.Booking.event_id==event_id,
            models.Booking.status=="CONFIRMED"  # Only cancel confirmed bookings
        ).all()
        
        # Update all confirmed bookings to CANCELLED status
        for booking in bookings:
            booking.status="CANCELLED"
        
        # Commit all changes (event status + booking statuses)
        db.commit()
        db.refresh(event)
        
        # =========================================================================
        # CACHE INVALIDATION: Delete all event cache entries
        # =========================================================================
        # When an event is cancelled, it no longer appears in ACTIVE event listings
        # All cached event pages become stale
        # Solution: Delete all "events:*" keys (all pagination pages)
        invalidated_keys = cache.delete_pattern("events:*")
        if invalidated_keys > 0:
            print(f"✅ Cache invalidation: Deleted {invalidated_keys} cached event pages")
        
        return {
            "message": f"Event {event_id} has been cancelled successfully!",
            "event_id": event_id,
            "bookings_cancelled": len(bookings),
            "cancelled_by": admin_user.username  # Log which admin performed the action
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Internal server error")
