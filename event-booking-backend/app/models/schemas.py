from pydantic import  BaseModel, Field
from datetime import datetime
from typing import Optional, List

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

