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
[Deploying to Vercel](#deploying-to-vercel-with-neon)).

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

**Backend:** Python, FastAPI, Pydantic, filelock, psycopg (online storage only). **Frontend:** React, TypeScript, Vite,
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

## Deploying to Vercel with Neon

Vercel serves the built React app and runs FastAPI as one Python function. Vercel keeps no
files, so online records are stored in a free [Neon](https://neon.com) PostgreSQL database, as
the same JSON documents SafeRide writes to disk locally. On your own computer nothing changes.

Both services have free plans, with limits that their owners can change. See
[Vercel Hobby](https://vercel.com/docs/plans/hobby) and [Neon pricing](https://neon.com/pricing).

### Steps

1. Sign in to [vercel.com](https://vercel.com) with GitHub. Choose **Add New > Project** and
   import this repository. Keep the root directory and the detected settings.
2. Before deploying, add these **Environment Variables**:

   | Name | Value |
   | --- | --- |
   | `SAFERIDE_ENV` | `production` |
   | `SAFERIDE_SEED_PASSWORD` | a private password, 8+ characters with letters and numbers |

3. Deploy. The pages will appear, but the API cannot start until the database exists.
4. In the project open **Storage**, add **Neon**, choose the free plan and the **Singapore**
   region (the function runs there), and connect it to the project. This adds `DATABASE_URL`.
5. Open **Deployments** and **Redeploy** the latest one.
6. Check `<your address>/api/health` returns `{"status":"ok"}`, then log in as
   `ali.raza@uol.edu.pk` with your password.

Later pushes to `main` deploy automatically.

### Good to know

- Demo accounts and rides are created once, on the first start. Demo rides are dated from that
  day, so connect the database shortly before a presentation.
- To start again with fresh demo data, run `DROP TABLE saferide_collections;` in Neon's SQL
  editor and redeploy. **This deletes every record.**
- Changing `SAFERIDE_SEED_PASSWORD` later does not change existing passwords.
- The first request after a quiet period is slower while the function and database wake.
- Anyone who knows the address can register. University emails are not verified.
- The failed-login limit is counted per running copy of the function, so it is weaker here.

### Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| Pages load but every action fails | Read the function's **Logs**; usually the database is not connected, then redeploy |
| Log says "Vercel keeps no files" | `DATABASE_URL` is missing |
| Log says "Cannot reach the database" | Check the Neon project and that `DATABASE_URL` is current |
| Demo login is rejected | The accounts were created with an earlier password, or the variable was missing |
| Log says "Choose a private password" | Set `SAFERIDE_SEED_PASSWORD` to something other than the published one |

[Deploying to Render](docs/DEPLOY_RENDER.md) is also supported.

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
