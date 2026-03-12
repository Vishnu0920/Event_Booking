from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from typing import List
from app.models import models, schemas
from app.models.schemas import UserCreate, UserResponse, UserDetailsResponse
from app.core import security
from app.api.deps import get_current_user


router=APIRouter(prefix="/users", tags=["Users"])

@router.post("/", response_model=UserResponse)
def create_user(user_in: UserCreate, db: Session=Depends(get_db)):
    # Check if user already exists
    existing_user=db.query(models.User).filter(models.User.username==user_in.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists!!")
    
    
    hashed_pwd = security.hash_password(user_in.password)

    new_user=models.User(
        username=user_in.username,
        password_hash=hashed_pwd,
        is_admin=user_in.is_admin
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user




@router.get("/", response_model=dict)
def view_all_users(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    List all users with pagination support.
    
    Query Parameters:
    - skip: Number of records to skip (default: 0)
    - limit: Number of records to return (default: 20, max: 100)
    
    Returns paginated users with metadata.
    """
    
    # Validate and constrain limit
    if limit > 100:
        limit = 100
    if limit < 1:
        limit = 1
    if skip < 0:
        skip = 0
    
    # Get total count of users
    total = db.query(models.User).count()
    
    # If no users exist, return empty paginated response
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
    
    # Query users with pagination
    users = db.query(models.User)\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    # Convert SQLAlchemy models to Pydantic schemas for proper serialization
    user_responses = [UserResponse.from_orm(user) for user in users]
    
    return {
        "data": user_responses,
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
    

@router.get("/me", response_model=UserDetailsResponse)
def view_user_details(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found!")

    bookings = db.query(models.Booking).filter(models.Booking.user_id == user_id).all()

    return {
        "id": user.id,
        "username": user.username,
        "is_admin": user.is_admin,
        "created_at": user.created_at,
        "bookings": bookings
    }