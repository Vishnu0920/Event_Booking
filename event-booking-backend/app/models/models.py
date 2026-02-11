from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_admin = Column(Boolean, default=False)

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    event_name = Column(String)
    event_date = Column(DateTime)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    total_seats = Column(Integer)
    status = Column(String, default="ACTIVE") # ACTIVE or CANCELLED

class Booking(Base):
    __tablename__ = "bookings"
    booking_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    event_id = Column(Integer, ForeignKey("events.id"))
    no_of_seats_booked = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String, default="CONFIRMED") # CONFIRMED or CANCELLED

    event = relationship("Event", lazy="select")

    # Requirements: 1-4 seats and unique user-event pair
    __table_args__ = (
        UniqueConstraint('user_id', 'event_id', name='unique_booking_user_event'),
        CheckConstraint('no_of_seats_booked >= 1 AND no_of_seats_booked <= 4', name='check_seats_limit'),
    )