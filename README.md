# SafeRide: Student Carpool and Transport Management System

A university Object-Oriented Programming semester project. Students who drive offer their spare
seats, students who need transport request them, and the estimated fuel cost is split between
everyone in the car.

It has a Python OOP core used by two interfaces: a React web application and a command-line
application.

![Driver dashboard](docs/screenshots/desktop-driver-dashboard.png)

## Problem

Many students drive to campus with empty seats while others on the same route struggle to find
affordable transport. Arrangements made in group chats get lost, seats are promised twice, and
fuel shares are argued about afterwards.

## Objectives

- Connect student drivers with students travelling the same way.
- Keep seat counts correct: no overbooking, no double approval.
- Split fuel costs exactly and transparently.
- Demonstrate object-oriented design with one shared implementation of every business rule.

## Features

| Driver | Passenger |
| --- | --- |
| Register, log in, manage profile | Register, log in, manage profile |
| Add, edit and remove vehicles | Search by departure, destination, date and seats |
| Publish, edit, cancel and complete rides | See an estimated share before requesting |
| Accept or reject seat requests | Request and cancel seats |
| Confirmed passengers, upcoming trips, history | Booking status, upcoming trips, history |
| Dashboard and fuel breakdowns | Dashboard and expense history |

Both roles get notifications. Permissions are enforced by the Python services, not by the screens.

## Quick start (Windows PowerShell)

Requirements: Python 3.12 or newer, and Node.js 22 or newer.

```powershell
git clone https://github.com/muhammadmilhan97/SafeRide-Student-Carpool-and-Transport-Management-System.git
cd SafeRide-Student-Carpool-and-Transport-Management-System

# 1. Backend
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\python -m saferide.seed          # optional demo data

# 2. Web frontend (built once, then served by Python)
cd ..\frontend
npm ci
npm run build

# 3. Run
cd ..\backend
.\.venv\Scripts\python -m saferide.main
```

Open <http://127.0.0.1:8000>. Interactive API documentation is at
<http://127.0.0.1:8000/api/docs>. Linux and macOS commands are in the
[setup guide](docs/SETUP_GUIDE.md).

### Other ways to run it

```powershell
# from the backend folder
.\.venv\Scripts\python -m saferide.cli        # command-line application
.\.venv\Scripts\python -m saferide.showcase   # OOP demonstration (uses temporary data)

# frontend development with live reload (keep the backend running)
cd ..\frontend
npm run dev                                   # http://localhost:5173
```

## Demo accounts

Created by `python -m saferide.seed`. Every account uses the password `SafeRide123`.

| Role | Name | Email |
| --- | --- | --- |
| Driver | Ali Raza | `ali.raza@uol.edu.pk` |
| Driver | Hina Shah | `hina.shah@ucp.edu.pk` |
| Passenger | Sara Khan | `sara.khan@uol.edu.pk` |
| Passenger | Usman Tariq | `usman.tariq@ucp.edu.pk` |
| Passenger | Ayesha Noor | `ayesha.noor@cuilahore.edu.pk` |

The seed command does nothing if any of these accounts already exists, so it never overwrites
your records. These are public demonstration credentials; a public server refuses this password (see
[Deploying to Render](#deploying-to-render)).

## A five-minute demonstration

1. Run the seed command and start the server.
2. Log in as **Ali** (driver). The dashboard shows tomorrow's ride and Usman's pending request.
3. In a private window, log in as **Ayesha** (passenger), search "johar" and request a seat.
4. Back as Ali, open *Booking requests* and accept. Free seats drop and each share is recalculated.
5. As Ayesha, the dashboard now shows the confirmed journey and the driver's number.
6. Start the CLI and log in as Sara: the same records, the same rules.
7. Run `python -m saferide.showcase` to walk through the OOP concepts.

## Architecture

```
React web app ──HTTP──▶ FastAPI ──┐
                                  ├──▶ Services ──▶ Domain model
Command-line app ─────────────────┘        │
                                           ▼
                                  Repositories ──▶ JSON files in data/
```

Business rules exist only in the Python `domain` and `services` packages. See
[ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Object-oriented design

Abstract `User` with `Driver` and `Passenger` subclasses, encapsulated seat accounting, a booking
state machine, pluggable expense-splitting strategies, generic repositories and a custom
exception hierarchy. See [OOP_CONCEPTS.md](docs/OOP_CONCEPTS.md) and the
[class diagram](docs/CLASS_DIAGRAM.md).

## Technology

**Backend:** Python, FastAPI, Pydantic, filelock. **Frontend:** React, TypeScript, Vite,
Tailwind CSS, Radix UI primitives styled in the shadcn manner, Lucide icons, Motion, React Router,
TanStack Query, React Hook Form and Zod. **Quality:** pytest, Ruff, mypy, Vitest, React Testing
Library, ESLint and Playwright. Fonts are bundled locally; no external services are needed.

## Project structure

```
backend/
  saferide/
    domain/         entities, value objects, invariants
    services/       use cases and business rules
    repositories/   abstract repository and JSON storage
    exceptions/     error hierarchy
    api/            FastAPI routes and schemas
    cli/            command-line interface
    app.py          composition root
    seed.py         demo data
    showcase.py     OOP demonstration
  tests/
frontend/
  src/              components, layouts, pages, hooks, services, types
  e2e/              Playwright workflows
data/               JSON records (created at run time, never committed)
docs/
```

## Deploying to Render

SafeRide runs as **one free Render Web Service**: FastAPI serves both `/api` and the built React
app, so there is no separate frontend service, no API address to configure and no CORS to open.
The settings are in [`render.yaml`](render.yaml).

> **Records are temporary.** A free service has no persistent disk. Every account, ride and
> booking is erased when the service restarts, redeploys, or sleeps after 15 minutes without
> visitors. Demo data is recreated at each start; anything you add yourself is not.

Other [free-plan limits](https://render.com/docs/free): the first visit after a sleep takes about a
minute, the processor is small so signing in is slow, there is no Shell, and Render may restart
the service at any time.

### Steps in the Render Dashboard

1. Sign in and give Render's GitHub app access to your fork.
2. Choose **New > Blueprint**, select this repository and the `main` branch.
3. When asked for `SAFERIDE_SEED_PASSWORD`, type a private password (8 or more characters with
   letters and numbers). It becomes the password of the demo accounts.
4. Apply, wait for the first deploy, then open the address Render shows for the service.
5. Check `<your address>/api/health`. It should return `{"status":"ok"}`.
6. Log in as `ali.raza@uol.edu.pk` with your password.

Automatic deploys are off. To release a new version, merge it into `main` and choose
**Manual Deploy > Deploy latest commit**.

**Before a presentation:** open the site a few minutes early and keep the tab in use. A sleep in
the middle would sign everyone out and undo what you showed.

If you create the service by hand (**New > Web Service**), use these values.

| Setting | Value |
| --- | --- |
| Runtime | Python 3 (version from `.python-version`) |
| Instance type | Free |
| Branch | `main` |
| Root directory | leave empty |
| Build command | `pip install -c backend/constraints.txt -e ./backend && npm --prefix frontend ci --include=dev && npm --prefix frontend run build` |
| Start command | `python -m saferide.main --host 0.0.0.0 --port $PORT` |
| Health check path | `/api/health` |

Keep `-e` in the build command: the server finds the built web app relative to the source code.

### Environment variables

| Variable | Value | Purpose |
| --- | --- | --- |
| `SAFERIDE_ENV` | `production` | Secure cookies, HTTPS and content security headers, no CORS |
| `SAFERIDE_TEMPORARY_STORAGE` | `true` | Allow running without a disk |
| `SAFERIDE_DATA_DIR` | `/tmp/saferide-data` | Where the JSON files live |
| `SAFERIDE_SEED_PASSWORD` | your own | Recreate demo accounts at start-up; the published password is refused |
| `SAFERIDE_TIMEZONE` | `Asia/Karachi` | Ride times are local; Render servers run on UTC |
| `NODE_VERSION` | `24.18.1` | Node.js used to build the web app |

No secret key or database address is needed. Render sets `PORT` and `RENDER` itself.

### Keeping records permanently

This needs a paid instance. In `render.yaml` set `plan: 0.5c-512mb`, add the disk below, set
`SAFERIDE_DATA_DIR` to `/var/data`, and delete `SAFERIDE_TEMPORARY_STORAGE` and
`SAFERIDE_SEED_PASSWORD`. Without the temporary-storage switch the server refuses to start on
Render unless that disk folder exists.

```yaml
    disk:
      name: saferide-data
      mountPath: /var/data
      sizeGB: 1
```

### Troubleshooting a deploy

| Symptom | Cause and fix |
| --- | --- |
| Log says "No persistent storage" | `SAFERIDE_TEMPORARY_STORAGE` is not `true` |
| Demo login is rejected | Set `SAFERIDE_SEED_PASSWORD` in the service's **Environment** page |
| Log says "Choose a private password" or the password is too weak | Pick another password |
| Log says "The web app has not been built" | Use the full build command, then deploy again |
| `npm: command not found` or Vite fails to run | Check the runtime is Python 3 and `NODE_VERSION` is set |
| Health check fails, service never goes live | Read the service log; the start command must use `$PORT` and `0.0.0.0` |
| Accounts or rides have disappeared | Expected on the free plan |
| Logged out immediately on your own computer | `SAFERIDE_ENV=production` needs HTTPS; unset it locally |

## Testing

```powershell
cd backend
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\ruff check .
.\.venv\Scripts\mypy

cd ..\frontend
npm test
npm run typecheck
npm run lint
npx playwright install chromium   # first time only
npm run test:e2e
```

Results are recorded in [TESTING.md](docs/TESTING.md).

## Screenshots

| Search results | Ride details |
| --- | --- |
| ![Search results](docs/screenshots/desktop-passenger-results.png) | ![Ride details](docs/screenshots/desktop-passenger-ride-details.png) |

| Landing page | Mobile dashboard |
| --- | --- |
| ![Landing page](docs/screenshots/desktop-landing.png) | ![Mobile dashboard](docs/screenshots/mobile-driver-dashboard.png) |

## Limitations

- JSON storage suits a class project on one computer, not a large or multi-server deployment.
- Identity is not verified: email addresses are format-checked only, with no confirmation mail,
  and driving licences are not checked.
- No GPS, maps, payments, chat or password reset.
- Rides are assumed to last 90 minutes when detecting overlaps.
- Times are one local zone: the computer's own in development, `SAFERIDE_TIMEZONE` on a server.
- Failed-login limits are held in memory and reset when the server restarts.
- Running it publicly would need HTTPS and `SAFERIDE_COOKIE_SECURE=true`.

## Future improvements

Database storage through a new `Repository` implementation, email verification and password
reset, recurring rides, driver ratings, map-based matching, and more `SplitStrategy` policies.

## Documentation

[Overview](docs/PROJECT_OVERVIEW.md) · [Architecture](docs/ARCHITECTURE.md) ·
[OOP concepts](docs/OOP_CONCEPTS.md) · [Class diagram](docs/CLASS_DIAGRAM.md) ·
[Use cases](docs/USE_CASES.md) · [API](docs/API_DOCUMENTATION.md) ·
[Setup](docs/SETUP_GUIDE.md) · [Testing](docs/TESTING.md)
