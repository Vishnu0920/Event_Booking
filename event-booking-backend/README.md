API Design/Functions
Create Event- POST/events
List Events- GET/events
Get Event Details- GET/events/{event_id}
Book Event- POST/bookings
View User Bookings- GET/bookings/{user_id} -->This is temp. The user_id should come from auth token(GET/users/me/bookings)
Cancel Booking- POST/bookings/{booking_id}/cancel
Cancel Event- POST/events/{event_id}/cancel-->Clearly define what cancelling event does
USer Creation(DUring signup/reg)- POST/users
View Users(Admin)- GET/users
View User(Admin)- GET/users/{user_id}

DB Design

    Users Table
        id
        username
        password_hash
        created_at
        is_admin (TRUE/FALSE)


    Events Table
        id
        event_name
        event_date
        created_at
        total_seats
        status (ACTIVE/CANCELLED)


    Bookings Table
        booking_id
        user_id (FK-->user.id)
        event_id (FK-->events.id)
        no_of_seats_booked (can be from 1-4)
        created_at
        status (CONFIRMED/CANCELLLED)
        (user_id, event_id) should be unique so that same user cant have 2 bookings in the same event

Authorization(Planned for later)
Event creation restricted to admins
Booking restricted to authenticated users
JWT-based role enforcement to be added

Implementation Journey

    Database Architecture: The Virtual Link
        The Issue: The Booking table lacks the event_date field, but users need it in their booking confirmation. Adding it directly would cause "stale data" if the event date ever changed.

        The Fix: We implemented an ORM Relationship. By defining a relationship in SQLAlchemy, we created a virtual bridge between the Booking and Event tables. This allows the API to "reach into" the linked Event and pull the date dynamically without duplicating data.

    Database Design Choice: Why wwe dont store remaining seats separately
        f you stored a seats_remaining column, you would have to update it every single time a booking is created, cancelled, or modified. If a bug happened and that number got "out of sync" with the actual bookings, your database would be lying to you.
        By calculating it, we ensure the number is always 100% accurate based on the actual bookings in the system.
        Only time we'll actually need a separate column is when no of users is too large and querying over so many to calcualte the remaining seats is too slow(but here for our project we can query as it is fast and safer)
