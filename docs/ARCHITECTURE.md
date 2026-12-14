# Architecture

## Layers

```mermaid
flowchart TD
    Web[React web app] -->|HTTP and JSON| API[api: FastAPI routes]
    CLI[cli: menus] --> Services
    API --> Services[services: use cases]
    Services --> Domain[domain: entities and rules]
    Services --> Repos[repositories]
    Repos --> Domain
    Repos --> Storage[Storage]
    Storage --> Files[(JSONStorage: data/*.json)]
    Storage --> Database[(PostgresStorage: Neon)]
```

| Package | Responsibility | Depends on |
| --- | --- | --- |
| `saferide/domain` | Entities, value objects, invariants. No I/O. | `exceptions` |
| `saferide/repositories` | Turning entities into records and back; transactions; the two stores. | `domain` |
| `saferide/services` | Use cases, authorisation, cross-entity rules. | `domain`, `repositories` |
| `saferide/api` | HTTP routing, schemas, sessions, error mapping. | `services` |
| `saferide/cli` | Menus, input parsing, text output. | `services` |

`saferide/app.py` (`SafeRideApp`) is the composition root. It builds repositories and services
once and injects the clock, password hasher and expense calculator, which is what lets tests,
the seeder and the showcase control them.

## A request from click to disk

Accepting a booking:

1. The browser sends `POST /api/bookings/{id}/accept` with its session cookie.
2. `current_user` resolves the cookie to a `Driver`.
3. `BookingService.accept` opens a storage transaction.
4. It checks capability and ride ownership, then calls `Booking.accept()`. A second approval
   fails here, before any seat changes.
5. `Ride.reserve_seats()` refuses to go below zero.
6. `ExpenseService.recalculate` updates every share and a notification is recorded.
7. The transaction commits all changed files together, or nothing if any step raised.

The CLI calls the same method, so it behaves identically.

## Storage

Each collection is a file such as `rides.json`:

```json
{ "schema_version": 1, "records": [] }
```

Files: `users`, `vehicles`, `rides`, `bookings`, `activities` and `sessions`. Money is stored as
decimal strings, dates and times as ISO text, enums as their values.

- **Concurrency:** a thread lock plus a lock file, so the web server and CLI can run together.
- **Atomic writes:** write a temporary file, flush it, then replace the original.
- **Multi-file commits:** a journal is written first and replayed if the process stops midway.
- **Damage:** an unreadable or invalid file raises `StorageError` and is left untouched.

Every operation reads whole files. That is simple and safe at class-project scale and is the
main thing a database repository would change.

## Security

- PBKDF2-HMAC-SHA256, 600,000 iterations, per-password random salt, constant-time comparison.
- Random session tokens; only their SHA-256 hashes are stored. Sessions last 8 hours and can be
  revoked. Changing the password ends all of them.
- The browser holds the token in an `HttpOnly`, `SameSite=Strict` cookie that scripts cannot read.
- State-changing requests must carry JSON or the `X-SafeRide-Client` header (CSRF defence), and
  CORS allows only configured origins.
- Five failed logins lock that email for five minutes; errors do not reveal whether it exists.
- Response models list their fields explicitly, so password hashes are never serialised. A mobile
  number is revealed only to the other party of a relevant booking.
- No secret key is needed because sessions are stored server-side.

## Frontend

React pages fetch through one small client (`services/api.ts`) and TanStack Query. After any
successful change all visible data is refetched, because one action can alter seats, shares,
dashboards and notifications together. The browser never computes money: the API sends share
quotes. Form validation in the browser is for quick feedback; Python re-checks everything.
