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
        password
        created_at


    Events Table
        id
        event_name
        event_date
        created_at
        total_seats
        no_of_booked_seats #Remove as it can be derived from another table
        status


    Bookings Table
        booking_id
        user_id
        event_id
        no_of_seats_booked 
        cretaed_at
        status



Authorization(Planned for later)
 Event creation restricted to admins
 Booking restricted to authenticated users
 JWT-based role enforcement to be added