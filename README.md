# Hotel Booking API

A REST API for booking hotel rooms, built with Django and Django REST Framework.
Hotel managers list their hotels and rooms. Guests book rooms for a range of dates.
The server makes sure a room is never booked twice for the same night.

## Features

- Token authentication (register, login, logout)
- Public browsing of hotels and their active rooms
- Hotel managers can create, edit and delete their own hotels and rooms
- Guests can book a room, view their bookings, edit them and cancel them
- Booking validation: date rules, room capacity, active rooms and overlap detection
- Prices calculated by the server, never trusted from the client
- Ownership rules enforced with custom permission classes
- Bookings are never hard-deleted, so history is kept (cancel changes the status)

## Tech stack

- Python 3.12+
- Django 6.x
- Django REST Framework (token authentication)
- SQLite (development database)

## Roles

There is a single `User` account type. What a person can do depends on what they own.

| Role | Who | Can do |
|---|---|---|
| Visitor | Not logged in | Browse hotels and rooms |
| Guest | Any logged-in user | Book rooms, manage their own bookings |
| Manager | A user who created a hotel | Manage their own hotels, rooms, and see bookings for them |

## Data model

```mermaid
erDiagram
    USER ||--o{ HOTEL : manages
    HOTEL ||--o{ ROOM : has
    ROOM ||--o{ BOOKING : "is booked in"
    USER ||--o{ BOOKING : makes

    HOTEL {
        string name
        string city
        text address
        time check_in_time
        time check_out_time
        text description
    }
    ROOM {
        string room_number
        string room_type
        int capacity
        decimal price_per_night
        bool is_active
    }
    BOOKING {
        date check_in
        date check_out
        int guests_count
        decimal total_price
        string status
    }
```

- A room number is unique inside one hotel (two hotels can both have a Room 101).
- A booking links one guest to one room for a range of dates.
- `status` is `confirmed`, `cancelled` or `completed`.
- Guests and rooms use `PROTECT`, so a room or user with bookings cannot be deleted.
  Deactivate the room (`is_active = false`) instead.

## Booking rules

When a guest books a room, the server checks these in order and stops at the first failure (HTTP 400):

1. The guest is logged in (401 otherwise).
2. A manager cannot book a room in their own hotel.
3. Check-in is not in the past.
4. Check-out is after check-in.
5. The room is active.
6. The number of guests does not exceed the room capacity.
7. The room has no overlapping confirmed booking.

**Overlap rule:** a new stay clashes with an existing one if the new check-in is before the
existing check-out **and** the new check-out is after the existing check-in. The comparison is
strict, so a guest can check in on the same day another guest checks out (same-day turnover).
Only `confirmed` bookings block a room; cancelled bookings free it again.

**Server-controlled fields:** `guest`, `room`, `total_price` and `status` are read-only for the client.
`total_price = nights x price_per_night`, calculated when the booking is made or its dates change.

**Editing and cancelling:**
- Only the guest who made a booking can view, edit or cancel it.
- Only `confirmed` bookings can be edited or cancelled.
- A booking can only be cancelled before its check-in date.
- `DELETE` on a booking cancels it (the row stays, status becomes `cancelled`).

## Getting started

```bash
# 1. Clone and enter the project
git clone <your-repo-url>
cd hotel_booking_api

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install django djangorestframework

# 4. Create the database tables
python manage.py migrate

# 5. (Optional) create an admin account for /admin/
python manage.py createsuperuser

# 6. Run the server
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/`.
A collection of ready-to-run requests is in `APIDOC.http` (works with the VS Code REST Client extension).

## Authentication

The API uses DRF token authentication.

1. Register, then log in to receive a token.
2. Send it on every protected request:

```
Authorization: Token <your token>
```

Logging out deletes the token on the server.

## API endpoints

### Authentication

| Method | URL | Auth | Description |
|---|---|---|---|
| POST | `/register/` | No | Create an account (`username`, `email`, `password`) |
| POST | `/login/` | No | Returns `{"token": "..."}` |
| POST | `/logout/` | Yes | Deletes the user's token |

### Hotels and rooms (public)

| Method | URL | Description |
|---|---|---|
| GET | `/hotels/` | List all hotels |
| GET | `/hotels/<h_id>/` | One hotel |
| GET | `/hotels/<h_id>/rooms/` | Active rooms of a hotel |

### Manager

All manager endpoints require a token, and only work for hotels the user manages (403 otherwise).

| Method | URL | Description |
|---|---|---|
| GET, POST | `/hotels/mine/` | List my hotels / create a hotel (I become its manager) |
| GET, PUT, PATCH, DELETE | `/hotels/mine/<h_id>/` | Manage one of my hotels (DELETE returns 409 if it has bookings) |
| GET, POST | `/hotels/mine/<h_id>/rooms/` | List all rooms (including inactive) / add a room |
| GET, PUT, PATCH, DELETE | `/hotels/mine/<h_id>/rooms/<room_number>/` | Manage one room (DELETE returns 409 if it has bookings, deactivate instead) |
| GET | `/hotels/mine/<h_id>/bookings/` | All bookings in my hotel, with guest details. Optional `?status=` filter |
| GET | `/hotels/mine/<h_id>/rooms/<room_number>/bookings/` | Bookings for one room. Optional `?status=` filter |

### Guest bookings

| Method | URL | Description |
|---|---|---|
| POST | `/hotels/<h_id>/rooms/<room_number>/bookings/` | Book this room |
| GET | `/hotels/<h_id>/rooms/<room_number>/bookings/` | My bookings for this room |
| GET | `/bookings/` | All my bookings, with room and hotel details |
| GET | `/bookings/<id>/` | One of my bookings, with room and hotel details |
| PUT, PATCH | `/bookings/<id>/` | Change dates or guest count (price is recalculated) |
| DELETE | `/bookings/<id>/` | Cancel the booking |

## Example requests

**Register and log in**

```http
POST /register/
Content-Type: application/json

{"username": "asha", "email": "asha@example.com", "password": "a-strong-password"}
```

```http
POST /login/
Content-Type: application/json

{"username": "asha", "password": "a-strong-password"}
```

**Create a hotel (becomes its manager)**

```http
POST /hotels/mine/
Authorization: Token <token>
Content-Type: application/json

{
  "name": "Sea Breeze",
  "city": "Goa",
  "address": "12 Beach Road",
  "check_in_time": "14:00",
  "check_out_time": "11:00",
  "description": "Beachfront hotel"
}
```

**Add a room**

```http
POST /hotels/mine/1/rooms/
Authorization: Token <token>
Content-Type: application/json

{"room_number": "102", "room_type": "double", "capacity": 2, "price_per_night": "1500.00"}
```

**Book a room (as another user)**

```http
POST /hotels/1/rooms/102/bookings/
Authorization: Token <guest token>
Content-Type: application/json

{"check_in": "2026-12-10", "check_out": "2026-12-13", "guests_count": 2}
```

Response (`201 Created`):

```json
{
  "id": 1,
  "check_in": "2026-12-10",
  "check_out": "2026-12-13",
  "guests_count": 2,
  "total_price": "4500.00",
  "status": "confirmed",
  "guest": 3,
  "room": 2
}
```

**Validation error example (`400`)**

```json
{"room": ["Room is already booked for these dates"]}
```

## Status codes

| Code | Meaning |
|---|---|
| 200 / 201 | Success / created |
| 400 | Validation failed (dates, capacity, overlap, wrong booking status) |
| 401 | Missing or invalid token |
| 403 | Logged in, but not allowed (for example, not the hotel's manager) |
| 404 | Hotel, room or booking not found |
| 409 | Cannot delete: it has bookings |

## Project structure

```
hotel_booking_api/
├── manage.py
├── APIDOC.http              # ready-to-run requests
├── hotel_booking_api/       # project settings and root URLs
└── bookings/
    ├── models.py            # HotelDb, RoomDb, BookingDb
    ├── serializers.py       # validation and price calculation
    ├── views.py             # API views
    ├── permissions.py       # IsManager, IsGuest
    ├── admin.py
    └── tests.py
```

## Roadmap

- [ ] Availability search (`GET /hotels/<id>/rooms/available/?check_in=&check_out=&guests=`)
- [ ] Automated tests with `APITestCase`
- [ ] Pagination and a city filter on the hotel list
- [ ] Swagger / OpenAPI docs
- [ ] Switch to JWT authentication
- [ ] Prevent simultaneous double bookings with a row lock (`transaction.atomic` + `select_for_update`, needs PostgreSQL)
- [ ] Move to PostgreSQL and deploy
- [ ] Reviews, payments and notifications

## Before deploying

- Move `SECRET_KEY` out of `settings.py` and into an environment variable.
- Set `DEBUG = False` and fill in `ALLOWED_HOSTS`.
- Do not commit `db.sqlite3` (it is already in `.gitignore`).
