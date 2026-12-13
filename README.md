# EventHub

A backend API for a simplified event ticketing platform (Django + Django REST Framework).
Users can browse events, reserve seats, and cancel reservations.

## How to run

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API is served at `http://127.0.0.1:8000/api/`. Every request is logged in the terminal
by `RequestLoggingMiddleware` (method, path, status code, duration).

Run the automated checks with `python manage.py test`.

## Endpoints

### Events (`/api/events/`)
| Method | URL | Description |
|---|---|---|
| GET | `/api/events/` | List events. Filters: `?status=upcoming`, `?venue=bangalore` (case-insensitive contains) |
| POST | `/api/events/` | Create an event |
| GET | `/api/events/{id}/` | Retrieve one event (includes `reservations_count` of confirmed reservations) |
| PUT/PATCH | `/api/events/{id}/` | Update an event (`available_seats` may not exceed `total_seats`) |
| DELETE | `/api/events/{id}/` | Delete an event and its reservations |

### Reservations (`/api/reservations/`)
| Method | URL | Description |
|---|---|---|
| GET | `/api/reservations/` | List reservations. Filter: `?event_id=1` |
| POST | `/api/reservations/` | Reserve seats; deducts them from the event. Returns 400 if the event is completed/cancelled or seats are insufficient |
| GET | `/api/reservations/{id}/` | Retrieve one reservation |
| POST | `/api/reservations/{id}/cancel/` | Cancel a reservation and restore its seats. 400 if already cancelled |
| PUT/PATCH/DELETE | `/api/reservations/{id}/` | Standard ModelViewSet routes |

## Design decision

I wrapped the seat deduction and reservation creation in `transaction.atomic()` and
re-read the event with `select_for_update()` inside it. The brief says plain `create()` is
enough, but the check in `validate()` happens *before* the write, so two simultaneous
requests for the last seat could both pass it. Re-checking availability on a locked row
inside the transaction closes that gap, and the same transaction wrapper in `cancel`
guarantees the seat restore and status change succeed or fail together. (SQLite ignores the
row lock, but the code is correct for PostgreSQL/MySQL without changes.)
