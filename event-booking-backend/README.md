# Event Booking API - Backend Documentation

## Overview

This is a FastAPI-based event booking system that allows users to create events, browse available events, and make bookings for specific events. The system enforces constraints on seat availability and ensures data integrity through unique booking constraints and validated seat limits (1-4 seats per booking).

## Technology Stack

- **Framework**: FastAPI (modern, fast web framework with automatic API documentation)
- **Database**: SQLite (lightweight, file-based database at `app/db/seat_booking.db`)
- **ORM**: SQLAlchemy (object-relational mapping for database interactions)
- **Authentication**: JWT (JSON Web Tokens) via python-jose
- **Password Hashing**: bcrypt via passlib
- **Server**: Uvicorn (ASGI server for running FastAPI)
- **Validation**: Pydantic (data validation and serialization)
- **Caching**: Redis (in-memory cache for high-performance data retrieval)
- **Containerization**: Docker & Docker Compose (for Redis deployment)

## Project Structure

```
event-booking-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                      # Application entry point
│   ├── api/
│   │   ├── __init__.py
│   │   ├── users.py                 # User management endpoints
│   │   ├── events.py                # Event management endpoints
│   │   ├── bookings.py              # Booking management endpoints
│   │   └── deps.py                  # Authentication dependencies
│   ├── core/
│   │   ├── __init__.py
│   │   ├── database.py              # Database configuration and setup
│   │   ├── security.py              # Security utilities (JWT, password hashing)
│   │   └── cache.py                 # Redis caching utilities
│   ├── models/
│   │   ├── __init__.py
│   │   ├── models.py                # SQLAlchemy ORM models
│   │   └── schemas.py               # Pydantic schemas for request/response validation
│   ├── db/                          # Database storage directory
│   └── services/                    # Service layer (for future use)
├── tests/                           # Test directory
├── docker-compose.yml               # Docker Compose configuration for Redis
├── requirements.txt                 # Project dependencies
├── README.md                        # This file
└── PROGRESS_DETAILS.md              # Implementation progress tracking
```

## Setup and Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd event-booking-backend
```

### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install fastapi uvicorn sqlalchemy pydantic python-jose passlib bcrypt email-validator
```

Or if requirements.txt is set up:

```bash
pip install -r requirements.txt
```

**Required Packages:**

- `fastapi>=0.128.0` - Web framework
- `uvicorn>=0.40.0` - ASGI server
- `sqlalchemy>=2.0.46` - ORM library
- `pydantic>=2.0` - Data validation
- `python-jose>=3.5.0` - JWT token handling
- `passlib>=1.7.4` - Password hashing
- `bcrypt>=5.0.0` - Secure password hashing algorithm
- `email-validator>=2.3.0` - Email validation

### Step 4: Initialize Database

The database tables are automatically created when the application starts. The `main.py` file contains:

```python
Base.metadata.create_all(bind=engine)
```

This creates the following tables if they don't exist:

- `users` - User accounts
- `events` - Event listings
- `bookings` - User event bookings

### Step 5: Run the Application

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

**Additional options:**

- `--host 0.0.0.0` - Listen on all network interfaces
- `--port 8001` - Run on a different port
- `--reload` - Auto-restart on code changes (development only)

### Step 6: Access API Documentation

Once the server is running, view the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Database Design

### Users Table

Stores user account information.

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username VARCHAR UNIQUE NOT NULL,
    password_hash VARCHAR NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_admin BOOLEAN DEFAULT FALSE
);
```

**Fields:**

- `id` - Primary key, auto-generated
- `username` - Unique username for login
- `password_hash` - Hashed password (for security)
- `created_at` - Account creation timestamp
- `is_admin` - Boolean flag for admin privileges

---

### Events Table

Stores event details and availability information.

```sql
CREATE TABLE events (
    id INTEGER PRIMARY KEY,
    event_name VARCHAR NOT NULL,
    event_date DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_seats INTEGER NOT NULL,
    status VARCHAR DEFAULT 'ACTIVE'
);
```

**Fields:**

- `id` - Primary key, auto-generated
- `event_name` - Name/title of the event
- `event_date` - Date and time when the event occurs
- `created_at` - When the event was created
- `total_seats` - Maximum number of seats available
- `status` - Event status (`ACTIVE` or `CANCELLED`)

**Design Decision - Calculated Remaining Seats:**
Rather than maintaining a separate `seats_remaining` column, available seats are calculated dynamically from confirmed bookings. This approach ensures data integrity by:

- Preventing stale/incorrect data if booking records drift from the seats_remaining column
- Maintaining single source of truth (the bookings themselves)
- Automatically adjusting when bookings are cancelled

**Performance Note:** For the current project scale, this calculation is fast. If the system scales to handle millions of bookings, a denormalized `seats_remaining` column with proper synchronization could be implemented.

---

### Bookings Table

Stores user bookings for events with constraints.

```sql
CREATE TABLE bookings (
    booking_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    event_id INTEGER NOT NULL,
    no_of_seats_booked INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR DEFAULT 'CONFIRMED',
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(event_id) REFERENCES events(id),
    UNIQUE(user_id, event_id),
    CHECK(no_of_seats_booked >= 1 AND no_of_seats_booked <= 4)
);
```

**Fields:**

- `booking_id` - Primary key, auto-generated
- `user_id` - Foreign key to users table
- `event_id` - Foreign key to events table
- `no_of_seats_booked` - Number of seats booked (1-4)
- `created_at` - Booking creation timestamp
- `status` - Booking status (`CONFIRMED` or `CANCELLED`)

**Constraints:**

- **Unique Constraint** `(user_id, event_id)`: Prevents duplicate bookings - a user can only have one active booking per event
- **Check Constraint** `no_of_seats_booked`: Enforces seat limit of 1-4 seats per booking

**Relationships:**

- `event` - SQLAlchemy relationship to Event model, loaded via ORM relationship. Allows accessing event details (including event_date) directly from booking objects without separate queries.

---

## Database Architecture & Design Decisions

### The Virtual Link: ORM Relationships

**The Problem:** The Bookings table doesn't store the event_date field, but users need the event date in their booking confirmation.

**The Solution:** Instead of duplicating event_date in the bookings table (causing stale data issues if event dates change), we implemented an SQLAlchemy ORM relationship:

```python
# In models.py
class Booking(Base):
    event = relationship("Event", lazy="select")
```

This creates a "virtual bridge" between Bookings and Events tables. When a booking is retrieved, the API automatically loads the linked Event object, allowing access to `booking.event.event_date` without data duplication.

### Why No Seats Remaining Column

Storing a `seats_remaining` column separately introduces the "data drift" problem:

1. Every booking/cancellation requires updating two places (Bookings table + Events table)
2. If a bug occurs, the `seats_remaining` value becomes unreliable
3. The source of truth becomes unclear

**Our Approach:** Calculate remaining seats by:

```
remaining_seats = total_seats - SUM(booked_seats where status='CONFIRMED')
```

This ensures:

- Single source of truth (confirmed bookings)
- Data consistency guaranteed by database integrity
- Automatic accuracy when bookings are cancelled

For our current scale, this query is fast and safe. Optimization can be added later if needed.

---

## API Routes and Design

### Base URL

```
http://localhost:8000
```

### Health Check

**GET** `/health`

Simple health check endpoint to verify the API is running.

**Response (200):**

```json
{
  "status": "ok"
}
```

---

## Authentication Endpoints

### Login

**POST** `/login`

Authenticate user with username and password, receive JWT token for subsequent requests.

**Request Body (form-encoded):**

```
username=john_doe&password=securepassword123
```

**Parameters:**

- `username` (string, required) - User's username
- `password` (string, required) - User's password

**Response (200):**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Errors:**

- `401` - Invalid username or password

**Token Usage:**

Include the token in subsequent requests:

```
Authorization: Bearer <access_token>
```

**Token Expiration:** 60 minutes

---

## User Endpoints

### Create User (Register)

**POST** `/users/`

Create a new user account.

**Request Body:**

```json
{
  "username": "john_doe",
  "password": "securepassword123",
  "is_admin": false
}
```

**Parameters:**

- `username` (string, required) - Unique username
- `password` (string, required) - User password (automatically hashed with bcrypt before storage)
- `is_admin` (boolean, optional) - Admin flag, defaults to false

**Response (200):**

```json
{
  "id": 1,
  "username": "john_doe",
  "is_admin": false,
  "created_at": "2026-02-26T10:30:00"
}
```

**Errors:**

- `400` - Username already exists

---

### List All Users

**GET** `/users/`

Retrieve all registered users. Currently unrestricted but should be restricted to admins in the future.

**Response (200):**

```json
[
  {
    "id": 1,
    "username": "john_doe",
    "is_admin": false,
    "created_at": "2026-02-26T10:30:00"
  },
  {
    "id": 2,
    "username": "admin_user",
    "is_admin": true,
    "created_at": "2026-02-25T15:20:00"
  }
]
```

**Errors:**

- `404` - No users found

---

### View Current User Details

**GET** `/user/me`

Retrieve details of the authenticated user, including their bookings. **Requires JWT authentication.**

**Headers:**

```
Authorization: Bearer <token>
```

**Response (200):**

```json
{
  "id": 1,
  "username": "john_doe",
  "is_admin": false,
  "created_at": "2026-02-26T10:30:00",
  "bookings": [
    {
      "booking_id": 1,
      "user_id": 1,
      "event_id": 1,
      "no_of_seats_booked": 2,
      "status": "CONFIRMED",
      "created_at": "2026-02-26T11:00:00",
      "event": {
        "id": 1,
        "event_name": "Annual Conference 2026",
        "event_date": "2026-05-15T14:00:00",
        "total_seats": 100,
        "status": "ACTIVE",
        "created_at": "2026-02-26T10:00:00"
      }
    }
  ]
}
```

**Errors:**

- `401` - Unauthorized (invalid or missing JWT token)
- `404` - User not found

---

## Event Endpoints

### Create Event

**POST** `/events/`

Create a new event. Should be restricted to admin users.

**Request Body:**

```json
{
  "event_name": "Annual Conference 2026",
  "event_date": "2026-05-15T14:00:00",
  "total_seats": 100
}
```

**Parameters:**

- `event_name` (string, required) - Name of the event
- `event_date` (datetime, required) - Date and time of the event
- `total_seats` (integer, required) - Total available seats (must be > 0)

**Response (201):**

```json
{
  "id": 1,
  "event_name": "Annual Conference 2026",
  "event_date": "2026-05-15T14:00:00",
  "total_seats": 100,
  "status": "ACTIVE",
  "created_at": "2026-02-26T10:30:00"
}
```

**Errors:**

- `422` - Validation error (e.g., negative seats, missing fields)

---

### List All Events

**GET** `/events/`

Retrieve all active and cancelled events.

**Response (200):**

```json
[
  {
    "id": 1,
    "event_name": "Annual Conference 2026",
    "event_date": "2026-05-15T14:00:00",
    "total_seats": 100,
    "status": "ACTIVE",
    "created_at": "2026-02-26T10:30:00"
  }
]
```

---

### Get Event Details

**GET** `/events/{event_id}`

Retrieve details for a specific event.

**Path Parameters:**

- `event_id` (integer, required) - Event ID

**Response (200):**

```json
{
  "id": 1,
  "event_name": "Annual Conference 2026",
  "event_date": "2026-05-15T14:00:00",
  "total_seats": 100,
  "status": "ACTIVE",
  "created_at": "2026-02-26T10:30:00"
}
```

**Errors:**

- `404` - Event not found

---

### Get Event Availability

**GET** `/events/{event_id}/availability`

Check current seat availability for an event.

**Path Parameters:**

- `event_id` (integer, required) - Event ID

**Response (200):**

```json
{
  "event_id": 1,
  "event_name": "Annual Conference 2026",
  "total_seats": 100,
  "booked_seats": 45,
  "available_seats": 55
}
```

**Calculation:**

- `booked_seats` - Sum of all confirmed bookings for the event
- `available_seats` - Total seats minus booked seats (never shows negative)

**Errors:**

- `404` - Event not found

---

### Cancel Event

**POST** `/events/{event_id}/cancel`

Cancel an entire event and automatically cancel all associated confirmed bookings.

**⚠️ ADMIN-ONLY ENDPOINT** - Requires valid JWT token with admin privileges (`is_admin=True`)

**Path Parameters:**

- `event_id` (integer, required) - Event ID

**Headers:**

```
Authorization: Bearer <admin_jwt_token>
```

**Response (200):**

```json
{
  "message": "Event 1 has been cancelled successfully!",
  "event_id": 1,
  "bookings_cancelled": 5,
  "cancelled_by": "admin_username"
}
```

**Response Fields:**

- `message` - Confirmation message
- `event_id` - ID of the cancelled event
- `bookings_cancelled` - Number of confirmed bookings that were cancelled with this event
- `cancelled_by` - Username of the admin who performed the cancellation (audit trail)

**How It Works:**

1. **Authentication Check:** Validates JWT token in Authorization header
   - Returns `401 Unauthorized` if token is missing or invalid
2. **Admin Verification:** Checks if the authenticated user has `is_admin=True`
   - Returns `403 Forbidden` if user is authenticated but not an admin
   - Error message: "You do not have administrative privileges to perform this action."
3. **Event Existence Check:** Verifies the event exists in the database
   - Returns `404` if event not found
4. **Cancellation Status Check:** Confirms event is not already cancelled
   - Returns `400` if event is already in CANCELLED status
5. **Event Cancellation:** Updates the event status from "ACTIVE" to "CANCELLED"
6. **Cascade Cancellation:** Automatically marks all confirmed bookings as "CANCELLED"
   - Only confirmed bookings are affected
   - Already-cancelled bookings are left unchanged
7. **Atomic Transaction:** All changes are committed together
   - Either all succeed or all rollback if an error occurs
8. **Audit Logging:** Includes admin username in response for accountability

**Errors:**

- `401` - Authorization header missing or JWT token invalid/expired
- `403` - User is authenticated but does not have admin privileges
- `404` - Event does not exist
- `400` - Event is already cancelled
- `500` - Internal server error during transaction

**Example Request:**

```bash
curl -X POST "http://localhost:8000/events/1/cancel" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

**Example Response:**

```json
{
  "message": "Event 1 has been cancelled successfully!",
  "event_id": 1,
  "bookings_cancelled": 3,
  "cancelled_by": "admin_user"
}
```

**Example Flow:**

```
Initial State:
- Event 1: Status = "ACTIVE"
- Booking 1: Status = "CONFIRMED"
- Booking 2: Status = "CONFIRMED"
- Booking 3: Status = "CANCELLED" (already cancelled)

After POST /events/1/cancel (by admin):
- Event 1: Status = "CANCELLED"
- Booking 1: Status = "CANCELLED"
- Booking 2: Status = "CANCELLED"
- Booking 3: Status = "CANCELLED" (no change)

Response: {
  "message": "Event 1 has been cancelled successfully!",
  "event_id": 1,
  "bookings_cancelled": 2,
  "cancelled_by": "admin_user"
}
```

**Future Enhancements:**

- [x] Implement cascading cancellation of associated bookings
- [x] Add admin authorization checks (JWT + role verification)
- [ ] Add user notification system to notify affected users of cancellation
- [ ] Track cancellation reason in database
- [ ] Implement refund/credit mechanism if needed
- [ ] Send cancellation emails to affected users

---

## Booking Endpoints

### Book Event

**POST** `/bookings/`

Create a new booking for an event. Requires authentication.

**Headers:**

```
Authorization: Bearer <token>
```

**Request Body:**

```json
{
  "event_id": 1,
  "no_of_seats_booked": 2
}
```

**Parameters:**

- `event_id` (integer, required) - Event to book
- `no_of_seats_booked` (integer, required) - Number of seats (1-4)

**Response (201):**

```json
{
  "booking_id": 1,
  "user_id": 5,
  "event_id": 1,
  "no_of_seats_booked": 2,
  "status": "CONFIRMED",
  "created_at": "2026-02-26T10:35:00",
  "event": {
    "id": 1,
    "event_name": "Annual Conference 2026",
    "event_date": "2026-05-15T14:00:00",
    "total_seats": 100,
    "status": "ACTIVE",
    "created_at": "2026-02-26T10:30:00"
  }
}
```

**Validation & Constraints:**

1. Event must exist and be ACTIVE
2. Sufficient seats must be available
3. User cannot have multiple bookings for the same event (unique constraint)
4. Seats must be between 1-4 (check constraint)

**Errors:**

- `401` - Unauthorized (invalid/missing token)
- `400` - Event not found, event cancelled, insufficient seats, or duplicate booking
- `400` - Booking conflict (integrity constraint violation)
- `500` - Internal server error

**Implementation Notes:**

- Uses `get_current_user` dependency to extract user ID from JWT token
- Validates seat availability before creating booking
- Catches `IntegrityError` to handle race conditions and constraint violations
- Transaction is rolled back on error to maintain database integrity

---

### View User Bookings

**GET** `/bookings/{user_id}`

Retrieve all bookings for a specific user.

**Path Parameters:**

- `user_id` (integer, required) - User ID

**Response (200):**

```json
[
  {
    "booking_id": 1,
    "user_id": 5,
    "event_id": 1,
    "no_of_seats_booked": 2,
    "status": "CONFIRMED",
    "created_at": "2026-02-26T10:35:00",
    "event": {
      "id": 1,
      "event_name": "Annual Conference 2026",
      "event_date": "2026-05-15T14:00:00",
      "total_seats": 100,
      "status": "ACTIVE",
      "created_at": "2026-02-26T10:30:00"
    }
  }
]
```

**Errors:**

- `404` - No bookings found for user

**Future Enhancement:**
Should be replaced with `GET /users/me/bookings` to use authenticated user context instead of requiring user_id parameter.

---

### List All Bookings

**GET** `/bookings/`

Retrieve all bookings in the system. Should be restricted to admins.

**Response (200):**

```json
[
    {
        "booking_id": 1,
        "user_id": 5,
        "event_id": 1,
        "no_of_seats_booked": 2,
        "status": "CONFIRMED",
        "created_at": "2026-02-26T10:35:00",
        "event": { ... }
    }
]
```

**Errors:**

- `404` - No bookings found

---

### Cancel Booking

**PATCH** `/bookings/{booking_id}/cancel`

Cancel an existing booking. **Owner-Scoped or Admin-Only Endpoint**.

**⚠️ Authorization:** Only the booking owner or an admin user can cancel a booking.

**Path Parameters:**

- `booking_id` (integer, required) - Booking ID to cancel

**Headers:**

```
Authorization: Bearer <jwt_token>
```

**Response (200):**

```json
{
  "message": "Booking 1 has been cancelled successfully.",
  "booking_id": 1,
  "cancelled_by": "owner"
}
```

**Response Fields:**

- `message` - Confirmation message
- `booking_id` - The cancelled booking's ID
- `cancelled_by` - Who cancelled it: `"owner"` (user who made booking) or `"admin"` (admin user)

**Authorization Logic:**

```
IF user_id == booking.user_id (User is booking owner):
    ✅ ALLOW cancellation
ELSE IF user.is_admin == True (User is admin):
    ✅ ALLOW cancellation
ELSE:
    ❌ DENY with 403 Forbidden
```

**Validation:**

1. User must be authenticated (valid JWT token)
2. User must be either:
   - The booking owner (user_id matches booking.user_id), OR
   - An admin user (is_admin=True)
3. Booking must exist
4. Booking must not already be cancelled

**Errors:**

- `401` - No JWT token or invalid/expired token
- `403` - User is authenticated but not authorized to cancel this booking
- `404` - Booking not found
- `400` - Booking already cancelled
- `500` - Internal server error

**Example Request - Owner Cancels Own Booking:**

```bash
curl -X PATCH "http://localhost:8000/bookings/1/cancel" \
  -H "Authorization: Bearer <user_jwt_token>"
```

**Example Response (Owner):**

```json
{
  "message": "Booking 1 has been cancelled successfully.",
  "booking_id": 1,
  "cancelled_by": "owner"
}
```

**Example Request - Admin Cancels Someone Else's Booking:**

```bash
curl -X PATCH "http://localhost:8000/bookings/5/cancel" \
  -H "Authorization: Bearer <admin_jwt_token>"
```

**Example Response (Admin):**

```json
{
  "message": "Booking 5 has been cancelled successfully.",
  "booking_id": 5,
  "cancelled_by": "admin"
}
```

**Side Effects:**

- Status is changed from CONFIRMED to CANCELLED
- Seats become available for other users to book
- Calculated seat availability automatically updates

**Security Considerations:**

- Users cannot cancel other users' bookings (401 if they try)
- Admins can cancel any booking (for support/dispute resolution)
- Cancelled_by field provides audit trail of who performed the action

---

## Authentication & Authorization

### Current State

- **JWT Token Infrastructure**: Token parsing and validation functions are implemented (`create_access_token`, `verify_password`, `hash_password`)
- **OAuth2 Password Flow**: OAuth2PasswordBearer is configured in `deps.py`
- **Current User Dependency**: `get_current_user` dependency extracts user ID from JWT token and converts it to integer
- **Admin Verification**: `get_current_admin` dependency verifies admin status

### Implemented Security Features

1. **Password Hashing**: Passwords are hashed using bcrypt via passlib (utilities ready in `security.py`)
2. **JWT Support**: Token creation and validation functions implemented
3. **Token Configuration**:
   - Algorithm: HS256
   - Secret Key: `"mysecretkey"` (currently hardcoded - should be moved to environment variables)
   - Expiration: 60 minutes
4. **Type-Safe User ID Handling**: JWT user_id converted from string to integer for database queries
5. **Admin Authorization**: `get_current_admin` dependency for admin-only endpoints
6. **Booking Authorization**: Owner or admin can cancel bookings
7. **Event Cancellation**: Admin-only endpoint with cascade cancellation

### What's Missing

The following authorization features need to be implemented:

1. **User Authentication Endpoint** - `/auth/login` or `/token` endpoint to issue JWT tokens to authenticated users
2. **Password Hashing Integration** - Integrate `hash_password` when creating users, and `verify_password` during login
3. **Admin Role Enforcement** - Restrict endpoints to admin users:
   - `POST /events/` - Event creation
   - `GET /users/` - List all users
   - `POST /events/{event_id}/cancel` - Event cancellation
   - `GET /bookings/` - List all bookings
4. **Authenticated User Context** - Replace {user_id} parameters with authenticated user extraction
5. **Environment Variables** - Move SECRET_KEY and other configuration to `.env` file

### Token Usage Example

Once a login endpoint is implemented, users will:

1. **Obtain Token**:

```bash
POST /token
{
    "username": "john_doe",
    "password": "securepassword123"
}
# Response: {"access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...", "token_type": "Bearer"}
```

2. **Use Token for Protected Endpoints**:

```bash
GET /bookings/
Headers: {
    "Authorization": "Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

---

## Implementation Architecture Notes

### Dependency Injection Pattern

FastAPI uses dependency injection for:

- **Database Session**: `get_db()` - Provides a fresh database session for each request
- **Authentication**: `get_current_user()` - Extracts and validates JWT token to get user ID
- **Request Scoping**: Each request gets its own database session that's properly closed after response

Example from bookings endpoint:

```python
@router.post("/", response_model=schemas.BookingResponse)
def book_event(
    booking_in: schemas.BookingCreate,
    db: Session = Depends(get_db),  # Injected database session
    current_user_id: int = Depends(get_current_user)  # Injected authenticated user
):
    # Use db and current_user_id here
```

### Data Validation with Pydantic

Request data is automatically validated:

- Type checking
- Range validation (e.g., seats must be 1-4)
- Required field enforcement
- Status code 422 returned for validation errors

### Database Transaction Management

Bookings endpoint demonstrates proper transaction handling:

```python
try:
    db.add(new_booking)
    db.commit()  # Persist to database
    db.refresh(new_booking)  # Get auto-generated fields
    return new_booking
except IntegrityError:
    db.rollback()  # Revert on constraint violation
    raise HTTPException(...)
```

---

## Completed Features

### ✅ Authentication System (Session: Feb 26, 2026)

**Authentication Module** - Complete JWT-based authentication system

- ✅ Created `/login` endpoint with `OAuth2PasswordRequestForm`
- ✅ Implemented JWT token generation with 60-minute expiration
- ✅ Integrated password hashing using bcrypt (passlib)
- ✅ Implemented password verification for secure authentication
- ✅ Created dependency injection function `get_current_user()` for protected routes
- ✅ OAuth2PasswordBearer scheme configured in OpenAPI/Swagger UI
- ✅ Proper error handling with 401 Unauthorized for invalid credentials
- ✅ Token validation with `JWTError` exception handling
- ✅ User ID extraction from JWT claims

**Files Created:**

- `app/api/auth.py` - Login endpoint
- `app/api/deps.py` - Authentication dependencies
- `app/core/security.py` - Password hashing and JWT token utilities

**Integration:**

- ✅ User creation now hashes passwords with bcrypt
- ✅ OAuth2 security scheme configured in main.py
- ✅ Full API documentation with authentication examples

---

## Future Implementation Plans

Based on the current state of development, the following features are planned:

### 1. **Authentication Enhancement** (In Progress)

- Move SECRET_KEY to environment variables (.env file)
- Implement refresh token mechanism for improved UX
- Add token blacklist/logout functionality
- Implement token revocation on password change
- Add role-based access control decorators

### 2. **Role-Based Access Control (RBAC)** (High Priority)

- Restrict event creation to admin users only
- Restrict user listing to admin users only
- Restrict event cancellation to event creators or admins
- Restrict booking list access to admins

### 3. **Event Cancellation Logic** (Medium Priority)

- Define cancellation behavior for cascading bookings
- Decide: auto-cancel all bookings or keep history?
- Implement refund/notification system if applicable
- Add cancellation reason/notes field

### 4. **User Profile & Booking History**

- Implement `GET /users/me/bookings` with authentication
- Implement `GET /users/{user_id}` with full user details
- Add user profile update endpoint
- Add booking history with search/filter capabilities

### 5. **Advanced Booking Features**

- Booking modifications (change seat quantity)
- Seat selection preferences
- Waitlist functionality for fully booked events
- Payment integration placeholder

### 6. **API Enhancements**

- Pagination for list endpoints (events, bookings, users)
- Filtering and sorting capabilities
- Search functionality for events
- Rate limiting

### 7. **Error Handling & Validation**

- Custom exception classes
- Standardized error response format
- Input sanitization

### 8. **Logging & Monitoring**

- Request/response logging
- Error logging with context
- Performance monitoring

### 9. **Testing**

- Unit tests for models and schemas
- Integration tests for API endpoints
- Database transaction tests

### 12. **Database Optimization** (When needed)

- Add indexes for frequently queried fields (user_id, event_id, status)
- Consider materialized view for event availability if scale increases
- Connection pooling configuration

### 13. **Redis Caching**

- Cache event listings for improved performance
- Cache seat availability calculations
- Session management optimization

---

## Observations & Design Decisions

### 1. ORM Relationships vs. Duplicated Data

The Booking model includes an `event` relationship attribute that's automatically loaded when a booking is retrieved. This allows accessing `booking.event.event_date` without storing the date twice, ensuring data consistency.

### 2. Calculated vs. Stored Availability

Seat availability is calculated from confirmed bookings rather than stored in a separate column. This approach maintains a single source of truth and prevents data drift if bugs cause bookings and seats_remaining to become out of sync.

### 3. Constraint-Based Validation

The Bookings table enforces business logic through database constraints:

- **UniqueConstraint** on (user_id, event_id) prevents duplicate bookings
- **CheckConstraint** on no_of_seats_booked ensures 1-4 seat limit

This ensures data integrity at the database level, not just the application level.

### 4. Transaction Safety

The booking endpoint catches `IntegrityError` exceptions and rolls back transactions to maintain consistency, especially important in race conditions where multiple users might book the last available seats simultaneously.

### 5. Security Considerations

- ✅ Passwords are hashed before storage using bcrypt
- ✅ JWT authentication system implemented with token generation and validation
- ⚠️ JWT secret key should be moved to environment variables (currently hardcoded for development)
- 🔄 Admin operations need role-based access control implementation
- 🔄 Token refresh mechanism needed for better security

---

## Common Operations

### Starting the Development Server

```bash
# Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install fastapi uvicorn sqlalchemy pydantic python-jose passlib bcrypt email-validator

# Run server
uvicorn app.main:app --reload
```

### Database Reset

To reset the database and start fresh:

```bash
# Delete the database file
rm app/db/seat_booking.db

# Restart the server - database will be recreated
uvicorn app.main:app --reload
```

### Interactive API Testing

Once the server is running:

- Visit `http://localhost:8000/docs` for Swagger UI (interactive docs)
- Try endpoints directly in the browser
- See request/response examples and status codes

---

## Pagination

### Overview

All list endpoints (`GET /events/`, `GET /users/`, `GET /bookings/`, `GET /bookings/me`) support **offset-based pagination** to efficiently handle large datasets.

**Why Offset-Based Pagination?**

- Simple and intuitive for UI pagination ("show page 5")
- Works well for datasets with < 100k records
- Clients can jump to any page directly
- Perfect for event booking systems with manageable record counts

### Query Parameters

All paginated endpoints accept the following query parameters:

| Parameter | Type | Default | Max | Description                          |
| --------- | ---- | ------- | --- | ------------------------------------ |
| `skip`    | int  | 0       | ∞   | Number of records to skip from start |
| `limit`   | int  | 20      | 100 | Number of records to return per page |

### Response Format

All paginated endpoints return the same structure:

```json
{
  "data": [
    {
      /* list of items */
    }
  ],
  "pagination": {
    "skip": 0,
    "limit": 20,
    "total": 156,
    "pages": 8,
    "current_page": 1,
    "has_next": true,
    "has_previous": false
  }
}
```

**Pagination Metadata Fields:**

| Field          | Type | Description                     |
| -------------- | ---- | ------------------------------- |
| `skip`         | int  | Number of records skipped       |
| `limit`        | int  | Number of records returned      |
| `total`        | int  | Total records in database       |
| `pages`        | int  | Total number of pages           |
| `current_page` | int  | Current page number (1-indexed) |
| `has_next`     | bool | Whether next page exists        |
| `has_previous` | bool | Whether previous page exists    |

### Usage Examples

**Get first 20 events:**

```bash
curl "http://localhost:8000/events/?skip=0&limit=20"
```

**Get second page (records 20-39):**

```bash
curl "http://localhost:8000/events/?skip=20&limit=20"
```

**Get page 5 (with 10 items per page, skip = 40):**

```bash
curl "http://localhost:8000/events/?skip=40&limit=10"
```

**Get all users (max 100 per request):**

```bash
curl "http://localhost:8000/users/?skip=0&limit=100"
```

### Pagination Logic

For UI implementation:

```javascript
// Calculate skip from page number
skip = (page_number - 1) * limit;

// Calculate total pages
total_pages = Math.ceil(total / limit);

// Check if more pages exist
has_more_pages = skip + limit < total;
```

### Best Practices

1. **Default Limit**: Always use a reasonable default (20-50 items) to avoid large transfers
2. **Limit Cap**: Enforce a maximum limit (typically 100) to prevent DOS attacks
3. **Navigation**: Use `has_next` and `has_previous` for UI navigation buttons
4. **Caching**: Paginated endpoints can be cached by page (e.g., cache key = `events:skip:0:limit:20`)
5. **Filtering**: Always filter deleted/cancelled items before pagination

---

## Redis Caching

### Overview

Redis caching improves API response times by storing frequently-accessed data in memory instead of querying the database repeatedly.

**Performance Impact:**

- Database query: ~50-100ms
- Redis cache hit: ~1-5ms
- **Speed improvement: 10-50x faster** ⚡

**Currently Cached:**

- `GET /events/` - Event listings with pagination (all skip/limit combinations)

### How It Works

#### Cache Hit (Most Requests)

```
Request: GET /events/?skip=0&limit=20
  ↓
Check Redis for key "events:skip:0:limit:20"
  ↓
HIT: Data found in Redis (1-5ms)
  ↓
Return cached response immediately
```

#### Cache Miss (First Request or After Invalidation)

```
Request: GET /events/?skip=0&limit=20
  ↓
Check Redis → NOT FOUND (cache miss)
  ↓
Query database (50-100ms)
  ↓
Serialize response
  ↓
Store in Redis with 30-minute TTL
  ↓
Return to client
  ↓
Next request → Cache HIT ⚡
```

#### Cache Invalidation (When Events Change)

```
POST /events/ (create new event)
  ↓
Create event in database
  ↓
Delete all "events:*" keys from Redis
  ↓
Next GET /events/ request rebuilds cache with new event
```

### Setting Up Redis

#### Prerequisites

- Docker Desktop installed
- Docker Compose configured

#### Step 1: Start Redis Container

```bash
cd event-booking-backend

# Start Redis in background
docker-compose up -d

# Verify Redis is running
docker ps  # Should show "event-booking-redis" container

# Check Redis is responsive
docker-compose logs redis
```

**Output (when healthy):**

```
event-booking-redis  | Ready to accept connections
```

#### Step 2: Restart FastAPI Server

```bash
python -m uvicorn app.main:app --reload
```

**Output (when Redis connected):**

```
✅ Connected to Redis successfully
```

#### Step 3: (Optional) Monitor Cache

##### View Cache in Redis CLI

```bash
# Access Redis interactive terminal
docker exec -it event-booking-redis redis-cli

# Inside redis-cli:
> KEYS events:*              # List all cached event keys
> GET events:skip:0:limit:20 # View specific cache entry
> DBSIZE                      # Total keys in Redis
> FLUSHDB                     # Clear all cache (use carefully!)
> QUIT                        # Exit
```

##### Example Cache Monitoring Session

```bash
# Before any requests
redis-cli DBSIZE
(integer) 0

# After GET /events/?skip=0&limit=20
redis-cli DBSIZE
(integer) 1

redis-cli KEYS events:*
1) "events:skip:0:limit:20"

redis-cli TTL events:skip:0:limit:20
(integer) 1795  # Expires in ~30 minutes
```

### Cache TTL (Time-To-Live)

| Parameter    | Value                   | Rationale                                      |
| ------------ | ----------------------- | ---------------------------------------------- |
| TTL Duration | 30 minutes (1800s)      | Good balance between freshness and performance |
| TTL Strategy | Fixed expiration        | Simple and predictable                         |
| Invalidation | Manual on event changes | Ensures consistency                            |

**Why 30 minutes?**

- Events rarely change minute-by-minute
- Users accept seeing events added 5-30 min ago
- Massive performance gain for little staleness trade-off
- If event is updated, cache is manually invalidated

### Cache Key Structure

```
events:skip:{skip_value}:limit:{limit_value}

Examples:
- events:skip:0:limit:20      # First 20 events
- events:skip:20:limit:20     # Second page
- events:skip:100:limit:50    # Different page size
```

### Graceful Degradation

If Redis is **unavailable**, the API continues working normally:

```
Request: GET /events/?skip=0:limit=20
  ↓
Check Redis → CONNECTION FAILED
  ↓
⚠️ Cache disabled (warning logged)
  ↓
Query database instead
  ↓
Response returned (slower but working)
```

**Server log:**

```
⚠️  Redis connection failed: Error 10061 connecting to localhost:6379
⚠️  Continuing without caching (cache disabled)
```

### Stopping Redis

```bash
# Stop Redis container
docker-compose down

# Remove Redis data volume (optional)
docker volume rm event-booking-backend_redis_data
```

### Troubleshooting Redis

**Issue: "Connection refused" when starting server**

```
⚠️  Redis connection failed: Error 10061
```

**Solution:** Start Redis container

```bash
docker-compose up -d
```

**Issue: Redis container stops immediately**

```bash
# Check logs
docker-compose logs redis

# Restart with no cache (graceful degradation)
python -m uvicorn app.main:app --reload  # Works fine without Redis
```

**Issue: Cache not clearing after event creation**

```bash
# Verify Redis is connected
curl http://localhost:8000/health

# Check Redis manually
docker exec -it event-booking-redis redis-cli KEYS events:*
```

---

## Troubleshooting

### Issue: "Could not import module"

**Solution**: Ensure virtual environment is activated and dependencies are installed.

```bash
venv\Scripts\activate
pip install -r requirements.txt
```

### Issue: Database locked error

**Solution**: Close any other instances using the database and ensure proper session cleanup.

### Issue: Authentication errors (401)

**Solution**: Ensure you have a valid JWT token. Login with credentials at `/login` endpoint:

```bash
curl -X POST "http://localhost:8000/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user&password=password"
```

Add the returned token to your request headers:

```
Authorization: Bearer <your_token>
```

---

## Contributing Guidelines

When adding new features:

1. Follow the existing structure (models → schemas → API routes)
2. Use Pydantic schemas for request/response validation
3. Use SQLAlchemy models for database interactions
4. Implement proper error handling with HTTPException
5. Add docstrings explaining endpoint purpose and requirements
6. Test with the interactive API docs at `/docs`

---

## License

[Specify your license here]

---

## Contact & Support

For issues or questions:

- Check the API documentation at `http://localhost:8000/docs`
- Review the observations section above for design rationale
- Refer to the future plans section for upcoming features
