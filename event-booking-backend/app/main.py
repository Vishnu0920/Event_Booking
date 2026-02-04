from fastapi import FastAPI
from app.api import events, users, bookings

#Create the FastAPI instance
app=FastAPI(title="Event Booking API")

app.include_router(users.router)
app.include_router(events.router)
app.include_router(bookings.router)

#Define the health check endpoin
@app.get("/health")
def health_check():
    return {"status": "ok"}