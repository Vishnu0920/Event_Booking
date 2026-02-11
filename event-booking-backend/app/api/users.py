from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from typing import List
from app.models import models, schemas
from app.models.schemas import UserCreate, UserResponse

router=APIRouter(prefix="/users", tags=["Users"])

@router.post("/", response_model=UserResponse)
def create_user(user_in: UserCreate, db: Session=Depends(get_db)):
    # Check if user already exists
    existing_user=db.query(models.User).filter(models.User.username==user_in.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists!!")
    
    # TODO: Add password hashing later
    # For now, store the password as-is
    new_user=models.User(
        username=user_in.username,
        password_hash=user_in.password,
        is_admin=user_in.is_admin
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user




@router.get("/", response_model=List[UserResponse])
def view_all_users(db: Session=Depends(get_db)):
    users=db.query(models.User).all()
    return users
    

@router.get("/me/bookings")
def view_my_bookings():
    return {"User": "Current User", "Bookings": []}

@router.get("/{user_id}")
def view_user(user_id: int):
    return {"user_id": user_id}