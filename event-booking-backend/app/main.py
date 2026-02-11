from fastapi import FastAPI
from app.api import events, users, bookings
from app.core.database import engine, Base
from app.models.models import User, Event, Booking  # Import models directly

# This command creates the tables in SQLite if they don't exist
Base.metadata.create_all(bind=engine)

#Create the FastAPI instance
app=FastAPI(title="Event Booking API")

app.include_router(users.router)
app.include_router(events.router)
app.include_router(bookings.router)

#Define the health check endpoin
@app.get("/health")
def health_check():
    return {"status": "ok"}