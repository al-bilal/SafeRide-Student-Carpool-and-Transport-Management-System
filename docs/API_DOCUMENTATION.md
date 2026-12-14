# API documentation

Base URL `http://127.0.0.1:8000/api`. Interactive docs with every schema: `/api/docs`.

## Authentication

- **Browsers:** `register` and `login` set an `HttpOnly` session cookie. State-changing requests
  must send `Content-Type: application/json` or an `X-SafeRide-Client` header.
- **Scripts:** get a bearer token and send `Authorization: Bearer <token>`.

```bash
curl -X POST http://127.0.0.1:8000/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"ali.raza@uol.edu.pk","password":"SafeRide123"}'
# {"access_token":"...","token_type":"bearer"}
```

In `/api/docs`, send that header to call protected endpoints.

## Endpoints

| Method and path | Who | Purpose |
| --- | --- | --- |
| `POST /auth/register` | anyone | Create an account and sign in |
| `POST /auth/login` | anyone | Sign in (cookie) |
| `POST /auth/token` | anyone | Sign in (bearer token) |
| `POST /auth/logout` | anyone | End the session |
| `GET /auth/me` | signed in | Current user and unread count |
| `PATCH /users/me` | signed in | Change name or phone |
| `POST /users/me/password` | signed in | Change password, ending all sessions |
| `GET, POST /vehicles` | driver | List or add vehicles |
| `GET, PATCH, DELETE /vehicles/{id}` | owner | View, edit or remove |
| `GET /rides/search` | passenger | `departure`, `destination`, `travel_date`, `seats`, `sort=departure\|cost`, `page` |
| `GET /rides/mine?scope=all\|upcoming\|history` | driver | Own rides |
| `POST /rides` | driver | Publish |
| `GET /rides/{id}` | owner or passenger | Ride details |
| `PATCH /rides/{id}` | owner | Edit |
| `POST /rides/{id}/cancel`, `/complete` | owner | Change status |
| `GET /bookings?status=` | signed in | Own bookings, or requests on own rides |
| `POST /bookings` | passenger | Request seats |
| `GET /bookings/{id}` | passenger or driver on it | Booking details |
| `POST /bookings/{id}/accept`, `/reject` | ride owner | Review |
| `POST /bookings/{id}/cancel` | its passenger | Cancel |
| `GET /dashboard` | signed in | Role-specific figures |
| `GET /expenses` | signed in | Fuel splits and totals |
| `GET /notifications`, `POST /notifications/read` | signed in | Activity feed |
| `GET /meta` | anyone | Locations and limits |
| `GET /health` | anyone | Health check; `503` if records cannot be saved |

## Examples

Register:

```json
POST /api/auth/register
{
  "role": "driver",
  "full_name": "Ali Raza",
  "email": "ali.raza@uol.edu.pk",
  "student_id": "UOL-70123",
  "phone": "0300 1234567",
  "password": "SafeRide123"
}
```

Publish a ride (money is a decimal, returned as a string):

```json
POST /api/rides
{
  "vehicle_id": "VEH-1A2B3C4D5E6F",
  "departure": "Johar Town",
  "destination": "University of Lahore",
  "travel_date": "2027-01-15",
  "departure_time": "07:45",
  "seats_offered": 3,
  "fuel_expense": "1200",
  "notes": "Pickup near Emporium Mall."
}
```

Request a seat:

```json
POST /api/bookings
{ "ride_id": "RID-1A2B3C4D5E6F", "seats": 1 }
```

Response (shortened):

```json
{
  "id": "BKG-9F8E7D6C5B4A",
  "status": "pending",
  "seats": 1,
  "expense_share": "600.00",
  "can_cancel": true,
  "ride": { "departure": "Johar Town", "available_seats": 3 },
  "driver": { "full_name": "Ali Raza", "student_id": "UOL-70123", "phone": null }
}
```

## Errors

Every error has the same shape:

```json
{ "error": { "code": "booking_error", "message": "Only 1 seat(s) are still available.", "field": "seats" } }
```

| Status | Meaning |
| --- | --- |
| 401 | Not signed in, wrong credentials or expired session |
| 403 | Role or ownership does not permit it, or CSRF check failed |
| 404 | No such record (also used to hide other people's bookings) |
| 409 | Duplicate value or business rule conflict |
| 422 | Invalid input |
| 500 | Data could not be read or written |
