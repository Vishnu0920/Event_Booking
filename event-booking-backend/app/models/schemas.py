from pydantic import  BaseModel, Field
from datetime import datetime
from typing import Optional, List, Generic, TypeVar

#USER SCHEMAS
class UserCreate(BaseModel):
    username: str
    password: str
    is_admin: Optional[bool] = False

class UserResponse(BaseModel):
    id: int
    username: str
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True


#EVENT SCHEMAS
class EventCreate(BaseModel):
    event_name:str
    event_date: datetime
    total_seats: int=Field(..., gt=0) #Must be greater than 0

class EventResponse(BaseModel):
    id: int
    event_name: str
    event_date: datetime
    total_seats: int
    status: str
    created_at: datetime

    class Config:
        from_attributes=True


#BOOKING SCHEMAS
class BookingCreate(BaseModel):
    event_id: int
    no_of_seats_booked: int=Field(...,ge=1, le=4)

class BookingResponse(BaseModel):
    booking_id: int
    user_id: int
    event_id: int
    no_of_seats_booked: int
    status: str
    created_at: datetime
    event: EventResponse

    class Config:
        from_attributes=True


class UserDetailsResponse(BaseModel):
    id: int
    username: str
    is_admin: bool
    created_at: datetime
    bookings: List[BookingResponse] = []

    class Config:
        from_attributes = True


# PAGINATION SCHEMAS
class PaginationMetadata(BaseModel):
    """Metadata about pagination for list responses"""
    skip: int  # Number of records skipped
    limit: int  # Number of records requested
    total: int  # Total number of records in database
    pages: int  # Total number of pages
    current_page: int  # Current page number (1-indexed)
    has_next: bool  # Whether there's a next page
    has_previous: bool  # Whether there's a previous page


T = TypeVar('T')  # Generic type variable for pagination


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper for any list endpoint"""
    data: List[T]  # Actual data items
    pagination: PaginationMetadata  # Pagination metadata