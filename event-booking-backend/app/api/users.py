from fastapi import APIRouter

router=APIRouter(prefix="/users", tags=["Users"])

@router.post("/")
def create_user():
    #Logic: Hash password and then
    return {"message": "User Created Successfully"}

@router.get("/")
def view_all_users():
    return []

@router.get("/me/bookings")
def view_my_bookings():
    return {"User": "Current User", "Bookings": []}

@router.get("/{user_id}")
def view_user(user_id: int):
    return {"user_id": user_id}