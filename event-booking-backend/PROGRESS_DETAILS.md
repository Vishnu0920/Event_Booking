# Progress Details - Event Booking API

**Latest Date:** February 27, 2026

---

## Latest Updates (February 27, 2026) - Event Cancellation & Bug Fixes

### Summary

This session focused on implementing event cancellation functionality and fixing a critical Pydantic serialization error in the user details endpoint.

### Changes Made

#### 1. Bug Fix - Pydantic Serialization Error

**Issue:** `PydanticSerializationError: Unable to serialize unknown type: <class 'app.models.models.Booking'>`

**Root Cause:** The `view_user_details()` endpoint in `users.py` was returning raw SQLAlchemy `Booking` model instances without proper Pydantic schema conversion. The `UserDetailsResponse` schema had an untyped `bookings: list = []` field.

**Solution:**

- Updated `app/models/schemas.py`:
  - Added `List` import from `typing`
  - Reorganized schema definitions to place `EventResponse` before `BookingResponse` (dependency ordering)
  - Changed `BookingResponse` to properly reference `EventResponse` for nested event data
  - Updated `UserDetailsResponse.bookings` from `list` to `List[BookingResponse]`
  - Enabled Pydantic's `from_attributes=True` config for ORM model conversion

**Files Modified:**

- `app/models/schemas.py`

---

#### 2. Implemented Event Cancellation Endpoint

**Endpoint:** `POST /{event_id}/cancel`

**Functionality:**

- Cancels an event and all its associated bookings
- Similar structure to booking cancellation for consistency
- Includes proper error handling and transaction management

**Implementation Details:**

**File Modified:** `app/api/events.py`

**Code Structure:**

```python
@router.post("/{event_id}/cancel")
def cancel_event(event_id: int, db: Session=Depends(get_db)):
    """
    Cancel an event by ID and mark all associated bookings as cancelled.

    NOTE: In the future, we will implement authorization to ensure this endpoint
    can only be accessed by authorized users (e.g., admins).
    """
```

**Implementation Logic:**

1. **Event Existence Check:**
   - Queries database for event with matching `event_id`
   - Returns `404 Not Found` if event doesn't exist
   - Message: "Event with id {event_id} doesn't exist!"

2. **Event Status Validation:**
   - Checks if event status is already "CANCELLED"
   - Returns `400 Bad Request` if already cancelled
   - Message: "Event is already cancelled!"

3. **Event Cancellation:**
   - Updates the event's status field to "CANCELLED"
   - Uses SQLAlchemy ORM to modify the model instance

4. **Cascade Cancellation:**
   - Queries all bookings associated with the cancelled event
   - Filters for only "CONFIRMED" bookings (ignores already-cancelled bookings)
   - Iterates through each confirmed booking and updates status to "CANCELLED"
   - This ensures users with confirmed seats are aware their bookings are cancelled

5. **Transaction Commit:**
   - Commits all changes (event + related bookings) in a single transaction
   - Ensures atomicity: either all changes succeed or all rollback
   - Refreshes the event object to get server-generated values if any

6. **Response:**
   - Returns success message with event_id and count of cancelled bookings
   - Format:
     ```json
     {
       "message": "Event {event_id} has been cancelled successfully!",
       "event_id": event_id,
       "bookings_cancelled": <count>
     }
     ```

7. **Error Handling:**
   - Wraps entire operation in try-except block
   - Rolls back database transaction on any exception
   - Returns `500 Internal Server Error` with generic message for safety

**Functional Flow Diagram:**

```
POST /events/{event_id}/cancel
    ↓
Check if event exists
    ├─ EXISTS → Continue
    └─ NOT EXISTS → Return 404
    ↓
Check if event already cancelled
    ├─ CANCELLED → Return 400
    └─ ACTIVE → Continue
    ↓
Set event status to "CANCELLED"
    ↓
Fetch all CONFIRMED bookings for this event
    ↓
Update each booking status to "CANCELLED"
    ↓
Commit transaction
    ├─ SUCCESS → Return 200 with details
    └─ FAILURE → Rollback and return 500
```

**Future Authorization Implementation:**

A docstring note has been added indicating that authorization checks will be implemented later:

- Only admins should be able to cancel events
- Will use JWT authentication (similar to booking cancellation)
- Will leverage existing `get_current_user()` and admin role verification

---

#### 3. Implemented Admin Authorization for Event Cancellation

**Status:** ✅ **COMPLETED** - Admin authentication now enforced

**Purpose:**
Restrict event cancellation to admin users only. Only users with `is_admin=True` can cancel events.

**New Dependency Function in `app/api/deps.py`:**

```python
def get_current_admin(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """
    Dependency to verify that the current user is an admin.
    """
    # 1. Get user_id from JWT token
    user_id = get_current_user(token)

    # 2. Fetch user from database
    user = db.query(models.User).filter(models.User.id == user_id).first()

    # 3. Verify admin status
    if not user or not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have administrative privileges to perform this action."
        )

    return user  # Returns verified admin user object
```

**Implementation Logic:**

1. **Token Validation:**
   - Calls `get_current_user(token)` to validate JWT token
   - Extracts user_id from token payload
   - Returns `401 Unauthorized` if token is invalid/expired

2. **Database Lookup:**
   - Queries database for user matching extracted user_id
   - Ensures user still exists in system

3. **Admin Verification:**
   - Checks if user's `is_admin` field is `True`
   - Returns `403 Forbidden` if user is not an admin
   - Error message: "You do not have administrative privileges to perform this action."

4. **Return Value:**
   - Returns the complete `models.User` object if all checks pass
   - This object can be used in route handlers for logging/auditing

**Updated `cancel_event()` Function in `app/api/events.py`:**

```python
@router.post("/{event_id}/cancel")
def cancel_event(
    event_id: int,
    db: Session = Depends(get_db),
    admin_user: models.User = Depends(get_current_admin)  # <-- NEW
):
```

**Changed Behavior:**

| Aspect                      | Before  | After                               |
| --------------------------- | ------- | ----------------------------------- |
| **Authentication Required** | ❌ No   | ✅ Yes                              |
| **Token Needed**            | ❌ No   | ✅ JWT in Authorization header      |
| **Role Check**              | ❌ None | ✅ Admin-only (is_admin=True)       |
| **Error on Non-Admin**      | N/A     | `403 Forbidden`                     |
| **Log Which Admin**         | ❌ No   | ✅ Yes (added `cancelled_by` field) |

**Enhanced Response:**

Now includes which admin cancelled the event for audit trail:

```json
{
  "message": "Event {event_id} has been cancelled successfully!",
  "event_id": 1,
  "bookings_cancelled": 5,
  "cancelled_by": "admin_username"
}
```

**Security Flow:**

```
POST /events/1/cancel
    ↓
Does request have Authorization header with JWT?
    ├─ NO → Return 401 Unauthorized
    └─ YES → Continue
    ↓
Is JWT valid and not expired?
    ├─ NO → Return 401 Unauthorized
    └─ YES → Continue (extract user_id)
    ↓
Does user exist in database?
    ├─ NO → Return 403 Forbidden
    └─ YES → Continue
    ↓
Is user.is_admin == True?
    ├─ NO → Return 403 Forbidden ("You do not have administrative privileges...")
    └─ YES → Continue (now we KNOW user is authenticated admin)
    ↓
Execute event cancellation logic
    ├─ SUCCESS → Return 200 with admin username logged
    └─ FAILURE → Return 500
```

**Files Modified:**

- `app/api/deps.py` - Added `get_current_admin()` dependency
- `app/api/events.py` - Updated `cancel_event()` to require admin, added import for `get_current_admin`

---

#### 4. Implemented Booking Authorization & Fixed Type Mismatch Bug

**Status:** ✅ **COMPLETED** - Booking cancellation now has proper authorization and type safety

**Issues Fixed:**

**Bug #1: Type Mismatch (CRITICAL)**
- **Problem:** JWT tokens store user_id as strings (e.g., `"1"`), but database stores user IDs as integers (e.g., `1`)
- **Impact:** Authorization comparisons like `booking.user_id != current_user_id` would always be True because `1 != "1"`
- **Symptom:** Booking owners got `403 Forbidden` when trying to cancel their own bookings
- **Root Cause:** `get_current_user()` was returning JWT user_id without type conversion

**Bug #2: Missing Null Safety**
- **Problem:** If a user was deleted from database after login, the code would crash with `AttributeError: 'NoneType' object has no attribute 'is_admin'`
- **Impact:** Potential runtime errors on certain edge cases
- **Fix:** Added explicit null check before accessing user attributes

**Solutions Implemented:**

```python
# In app/api/deps.py - FIX TYPE MISMATCH
def get_current_user(token: str=Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, security.SECRET_KEY, algorithms=[security.ALGORITHM])
        user_id: str = payload.get("sub")  # JWT returns string
        if user_id is None:
            raise credentials_exception
        
        # CRITICAL FIX: Convert to integer for database comparison
        return int(user_id)  # Now returns integer!
    except JWTError:
        raise credentials_exception
    except ValueError:
        # Handle conversion failure gracefully
        raise credentials_exception
```

```python
# In app/api/bookings.py - ENHANCED AUTHORIZATION WITH NULL SAFETY
@router.patch("/{booking_id}/cancel")
def cancel_booking(
    booking_id: int, 
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user)  # Now guaranteed to be int!
):
    booking = db.query(models.Booking).filter(models.Booking.booking_id == booking_id).first()
    
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    current_user = db.query(models.User).filter(models.User.id == current_user_id).first()
    
    # FIX: Check if user exists before accessing properties
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found. Token may be invalid."
        )

    # AUTHORIZATION: Owner OR Admin can cancel
    # Now type-safe: both sides are integers!
    if booking.user_id != current_user_id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="You are not authorized to cancel this booking. Only the booking owner or an admin can cancel it."
        )
    
    # ... rest of cancellation logic ...
```

**Authorization Logic:**

```
IF user is booking owner:
    ✅ ALLOW cancellation
ELSE IF user is admin:
    ✅ ALLOW cancellation
ELSE:
    ❌ DENY with 403 Forbidden
```

**Test Results:**

| Scenario | Before Fix | After Fix | Result |
|----------|-----------|-----------|--------|
| Owner cancels own booking | 403 ❌ | 200 ✅ | Type conversion fixed |
| Admin cancels other's booking | Works ✅ | Works ✅ | Authorization logic correct |
| Stranger cancels other's booking | 403 ✅ | 403 ✅ | Properly denied |
| Deleted user tries to cancel | Crash ❌ | 401 ✅ | Null safety handles gracefully |

**Files Modified:**

- `app/api/deps.py` - Fixed `get_current_user()` to return integer type
- `app/api/bookings.py` - Enhanced authorization with null safety check and improved error messages

### Files Modified Summary

| File                    | Type     | Status      | Changes                                                                    |
| ----------------------- | -------- | ----------- | -------------------------------------------------------------------------- |
| `app/models/schemas.py` | Modified | ✅ Complete | Fixed Pydantic serialization, reorganized schema defs                     |
| `app/api/events.py`     | Modified | ✅ Complete | Implemented event cancellation + admin authorization enforcement          |
| `app/api/deps.py`       | Modified | ✅ Complete | Added `get_current_admin()`, fixed type mismatch in `get_current_user()`  |
| `app/api/bookings.py`   | Modified | ✅ Complete | Implemented booking authorization (owner/admin), added null safety check  |

---

**Date:** February 26, 2026
**Session Type:** Authentication & Security Implementation

---

## Summary

This session focused on implementing a complete authentication and security layer for the Event Booking API using JWT tokens and secure password hashing.

---

## Latest Updates (February 26, 2026) - Endpoint Refactoring

### Changes Made to User Endpoints

#### Routes Removed:

1. **`GET /users/{user_id}`** - Removed placeholder endpoint
2. **`GET /users/me/bookings`** - Removed placeholder endpoint (replaced with consolidated endpoint)

#### Routes Added:

1. **`GET /user/me`** - New authenticated endpoint that returns authenticated user details and bookings

### Files Modified:

#### `app/models/schemas.py`

- Added new `UserDetailsResponse` schema for `/user/me` endpoint
- Includes user details (id, username, is_admin, created_at) and bookings list

#### `app/api/users.py`

- Removed `view_my_bookings()` endpoint (GET `/users/me/bookings`)
- Removed `view_user()` endpoint (GET `/users/{user_id}`)
- Added `view_user_details()` endpoint (GET `/user/me`)
  - Accepts JWT authentication via `get_current_user` dependency
  - Returns authenticated user's information and bookings
  - Returns 404 error if user not found
  - Returns list of BookingResponse objects with nested event details

#### `README.md`

- Removed documentation for `/users/{user_id}` endpoint
- Removed documentation for `/users/me/bookings` endpoint
- Added comprehensive documentation for `/user/me` endpoint
- Includes example request/response showing bookings with full event details

### Key Implementation Details:

**Endpoint: GET /user/me**

- **Authentication:** Required (JWT token in Authorization header)
- **Response Model:** UserDetailsResponse
- **Fields Returned:**
  - `id` - User ID
  - `username` - User's username
  - `is_admin` - Admin status
  - `created_at` - Account creation timestamp
  - `bookings` - Array of BookingResponse objects with nested event details

**Security:**

- Protected by JWT authentication decorator
- Validates token and extracts user_id automatically
- Returns 401 if no valid token provided
- Returns 404 if user not found

---

## Changes Made

### 1. New Files Created

#### `app/api/auth.py`

- Implemented **POST** `/login` endpoint for user authentication
- Accepts `OAuth2PasswordRequestForm` with username and password
- Validates user credentials against hashed passwords stored in database
- Generates and returns JWT access token upon successful authentication
- Returns `401 Unauthorized` error for invalid credentials

#### `app/api/deps.py`

- Created dependency injection function `get_current_user()` for protected endpoints
- Implements `OAuth2PasswordBearer` scheme with token URL pointing to `/login`
- Validates JWT tokens using jose library
- Extracts and returns user ID from token payload
- Raises `401 Unauthorized` exception if token is missing, invalid, or expired

#### `app/core/security.py`

- **Password Hashing:**
  - `hash_password()` - Uses bcrypt to securely hash passwords
  - `verify_password()` - Verifies plain password against stored hash
- **JWT Token Management:**
  - `create_access_token()` - Generates JWT tokens with 60-minute expiration
  - Token includes user ID in `sub` claim and expiration time in `exp` claim
- **Security Configuration:**
  - `SECRET_KEY="mysecretkey"` (for development; should be environment variable in production)
  - `ALGORITHM="HS256"` for token encoding
  - `ACCESS_TOKEN_EXPIRE_MINUTES=60`

### 2. Modified Files

#### `app/main.py`

- Added import for `auth` router from `app.api`
- Implemented OAuth2 security scheme configuration in OpenAPI schema
- Added password flow with `/login` as token URL
- Included `auth` router in FastAPI instance
- Maintains existing routers: users, events, bookings

#### `app/api/users.py`

- Integrated password hashing with `security.hash_password()`
- Modified `create_user()` to hash password before storing in database
- Changed `password_hash` field assignment to use hashed value
- Preserved existing duplicate username validation

#### `app/api/events.py`

- Updated to support authentication dependencies (prepared for protected endpoints)

#### `app/api/bookings.py`

- Updated to support authentication dependencies (prepared for protected endpoints)

#### `README.md`

- Added comprehensive API documentation
- Documented all endpoints including HTTP methods and description
- Added example request/response formats for all endpoints
- Documented error responses for different scenarios

---

## Key Features Implemented

✅ **JWT Authentication** - Secure token-based authentication system  
✅ **Password Security** - Bcrypt hashing with verification capability  
✅ **Dependency Injection** - Reusable authentication dependency for protected routes  
✅ **OAuth2 Integration** - Full OAuth2PasswordBearer scheme in FastAPI  
✅ **Error Handling** - Proper HTTP status codes and error messages  
✅ **Token Expiration** - Automatic token expiration after 60 minutes

---

## Challenges Faced & Solutions

### Challenge 1: JWT Token Validation

**Problem:** Initial difficulty in extracting and validating JWT tokens from request headers without proper error handling.

**Solution:**

- Implemented try-except block in `get_current_user()` to catch `JWTError`
- Used `jwt.decode()` with explicit algorithm specification
- Extracted `sub` claim containing user ID from payload
- Provided clear error message: "Could not validate credentials"

### Challenge 2: Password Storage Security

**Problem:** Needed to ensure passwords are never stored in plain text and can be securely verified.

**Solution:**

- Integrated `passlib` library with bcrypt context
- Created dedicated `hash_password()` function for registration
- Implemented `verify_password()` for authentication
- Set bcrypt as deprecated-safe for future-proof hashing

### Challenge 3: OpenAPI Schema Configuration

**Problem:** FastAPI wasn't properly displaying OAuth2 authentication in Swagger UI.

**Solution:**

- This was because initially the OAuth2PasswordBearer was pointing to a wrong URL endpoint(it needs to point to the endpoint where the login functionality is defined i.e in this case \login)
- Manually configured OAuth2PasswordBearer scheme in OpenAPI schema
- Added security flows with token URL pointing to `/login`
- Ensured schema is cached and properly returned in `get_openapi_schema()` function

### Challenge 4: Integration with Existing Code

**Problem:** New authentication layer needed to integrate seamlessly with existing user, event, and booking endpoints.

**Solution:**

- Created `deps.py` as a clean dependency injection module
- Modified only necessary parts of existing routers
- Maintained backward compatibility with existing endpoints
- Left protected routes ready for future implementation

### Challenge 5: Token Expiration Management

**Problem:** Tokens needed automatic expiration for security but datetime handling required careful implementation.

**Solution:**

- Used `datetime.utcnow()` for consistent UTC time handling
- Added `timedelta` calculation for 60-minute expiration window
- Included `exp` claim in JWT payload for automatic validation

---

## Testing Notes

- Login endpoint returns valid JWT token format: `{"access_token": "...", "token_type": "bearer"}`
- Invalid credentials correctly return `401 Unauthorized` with appropriate message
- Password hashing creates unique hashes each time (bcrypt salt implementation)
- Users cannot register with duplicate usernames
- All endpoints properly documented in Swagger UI

---

## Next Steps & TODO

### ✅ Completed Features

- [x] Implement `verify_token` validation in protected endpoints
- [x] Add user_id to context for getting current user's data
- [x] Implement `/me` endpoint to get current authenticated user (as `/user/me`)
- [x] Complete `GET /users/me/bookings` with actual user bookings
- [x] Add admin role verification for restricted endpoints
- [x] Implement admin authorization for event cancellation
- [x] Implement booking authorization (owner/admin can cancel)
- [x] Fix JWT type mismatch bug (string to int conversion)

### 📋 Remaining TODO Items

#### High Priority (Security & Core Features)

- [ ] **Protect user creation endpoint** - Add admin-only restriction to `POST /events/`
  - Currently: Anyone can create events
  - Required: Only admins should create events
  - Dependency: Already have `get_current_admin()` - just add to endpoint

- [ ] **Protect event listing endpoints** - Decide visibility rules
  - Decision needed: Should cancelled events be visible to all or only admins?
  - Implement filtering based on user type if needed

- [ ] **Move `SECRET_KEY` to environment variables**
  - Current: Hardcoded `SECRET_KEY="mysecretkey"` in `app/core/security.py`
  - Required for production: Move to `.env` file
  - Use `python-dotenv` package
  - Keep default only for development

#### Medium Priority (User Experience)

- [ ] **Add email validation**
  - Implement optional email field for users
  - Use `email-validator` package
  - Send confirmation emails (future enhancement)

- [ ] **Implement token refresh mechanism**
  - Current: Tokens expire after 60 minutes, users must re-login
  - Add `POST /token/refresh` endpoint
  - Issue new access token using refresh token

- [ ] **Add rate limiting for login attempts**
  - Prevent brute force attacks
  - Use `slowapi` package
  - Limit: 5 attempts per minute per IP

- [ ] **Add soft delete for bookings/events**
  - Track deletion metadata (who deleted, when, why)
  - Add `deleted_at` and `deleted_by` fields to models

#### Low Priority (Future Enhancements)

- [ ] **Implement logout/token blacklist functionality**
  - Track revoked tokens in Redis cache
  - Not critical for MVP

- [ ] **Add user notification system**
  - Notify users when events are cancelled
  - Notify users when their bookings are cancelled
  - Requires email service integration

- [ ] **Add cancellation reason tracking**
  - Store reason when event is cancelled
  - Store reason when booking is cancelled

- [ ] **Implement refund/credit mechanism**
  - Track refunds for cancelled bookings
  - Add credit balance to user model

- [ ] **Add audit logging**
  - Create audit trail for all sensitive operations
  - Log: who did what, when, on which resource
  - Store in separate audit table

- [ ] **Add pagination for listing endpoints**
  - Current: Returns all records at once
  - Add `skip` and `limit` query parameters
  - Improve performance for large datasets

### 🧪 Testing Endpoints to Protect

The following endpoints may need authorization based on business rules:

**Definitely Admin-Only:**
- `POST /events/` - Create event
- `PATCH /events/{event_id}/cancel` - Cancel event (✅ DONE)
- Delete event endpoint (future)

**User-Scoped:**
- `GET /bookings/me` - View own bookings (✅ DONE)
- `PATCH /bookings/{booking_id}/cancel` - Cancel own booking (✅ DONE)
- `POST /bookings/` - Make booking (✅ DONE)

**Public/Read-Only:**
- `GET /events/` - List events (can anyone see cancelled events?)
- `GET /events/{event_id}` - Get event details
- `GET /events/{event_id}/availability` - Check availability
- `GET /users/` - List users (should be admin-only?)

### 📊 Protected Endpoints Status

| Endpoint | Method | Protected | By | Notes |
|----------|--------|-----------|----|----|
| `/users/` | POST | ✅ | Username unique | Users can self-register |
| `/users/` | GET | ❌ | None | Consider admin-only |
| `/user/me` | GET | ✅ | JWT + Current User | Own data only |
| `/login` | POST | ❌ | None | Public endpoint |
| `/events/` | POST | ❌ | **NEEDS** | Should be admin-only |
| `/events/` | GET | ❌ | None | Public, but filter cancelled? |
| `/events/{id}` | GET | ❌ | None | Public |
| `/events/{id}/availability` | GET | ❌ | None | Public |
| `/events/{id}/cancel` | POST | ✅ | Admin | Admin-only ✅ |
| `/bookings/` | POST | ✅ | JWT | Authenticated users only |
| `/bookings/me` | GET | ✅ | JWT | Own bookings only |
| `/bookings/{id}/cancel` | PATCH | ✅ | JWT | Owner or Admin |
| `/bookings/` | GET | ❌ | None | Should be admin-only |

---

**Current Session Summary:**
- 4 major features implemented
- 1 critical bug fixed (type mismatch)
- 1 security enhancement (null safety)
- 4 files modified
- Ready for testing and push to repository

---

## Files Modified Summary

| File                    | Type     | Status                                       |
| ----------------------- | -------- | -------------------------------------------- |
| `app/api/auth.py`       | New      | ✅ Complete                                  |
| `app/api/deps.py`       | New      | ✅ Complete                                  |
| `app/core/security.py`  | New      | ✅ Complete                                  |
| `app/main.py`           | Modified | ✅ Complete                                  |
| `app/api/users.py`      | Modified | ✅ Complete (Updated with /user/me endpoint) |
| `app/api/events.py`     | Modified | ✅ Complete                                  |
| `app/api/bookings.py`   | Modified | ✅ Complete                                  |
| `app/models/schemas.py` | Modified | ✅ Complete (Added UserDetailsResponse)      |
| `README.md`             | Modified | ✅ Complete (Updated endpoint documentation) |

---

**Total Files Changed:** 9 (3 new, 6 modified)
**Dependencies Added:** `python-jose[cryptography]`, `passlib[bcrypt]`, `python-multipart`
**Lines of Code Added:** ~150+ (authentication & security layer) + latest endpoint refactoring

---

_End of Progress Log_
