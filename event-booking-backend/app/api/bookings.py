from fastapi import APIRouter

router=APIRouter(prefix="/bookings", tags=["Bookings"])

@router.post("/")
def book_event():
    return {"message": "Booking Successful"}

@router.get("/{useer_id}")
def view_user_bookings(user_id: int):
    return {"user_id": user_id, "Bookings": []}

@router.post("/{booking_id}/cancel")
def cancel_booking(booking_id: int):
    return {"message": f"Booking {booking_id} cancelled"}

