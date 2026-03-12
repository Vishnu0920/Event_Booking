from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from app.api import auth, events, users, bookings
from app.core.database import engine, Base
from app.models.models import User, Event, Booking  # Import models directly

# This command creates the tables in SQLite if they don't exist
Base.metadata.create_all(bind=engine)

# Create the FastAPI instance
app = FastAPI(
    title="Event Booking API",
    description="API for event booking with authentication",
    version="1.0.0"
)

# Custom OpenAPI schema configuration
def get_openapi_schema():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Event Booking API",
        version="1.0.0",
        description="API for event booking with authentication",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "OAuth2PasswordBearer": {
            "type": "oauth2",
            "flows": {
                "password": {
                    "tokenUrl": "/login",
                    "scopes": {}
                }
            }
        }
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = get_openapi_schema

# Include routers
app.include_router(users.router)
app.include_router(events.router)
app.include_router(bookings.router)
app.include_router(auth.router)

# Health check endpoint
@app.get("/health")
def health_check():
    return {"status": "ok"}