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

SafeRide runs as **one Render Web Service**: FastAPI serves both `/api` and the built React app,
so there is no separate frontend service, no API address to configure and no CORS to open.
Records are JSON files on a **persistent disk**. The settings are in [`render.yaml`](render.yaml).

**Cost.** A persistent disk needs a paid instance. The smallest web instance (512 MB) is about
US$7 a month and a 1 GB disk about US$0.25 a month; check the
[current prices](https://render.com/pricing). Do not use the free plan: it cannot have a disk, so
every account and ride would be erased whenever the service restarted.

### Steps in the Render Dashboard

1. Sign in, add a payment method, and give Render's GitHub app access to your fork.
2. Choose **New > Blueprint**, select this repository and the `main` branch.
3. Review the plan (one web service named `saferide` with a 1 GB disk) and apply it.
4. Wait for the first deploy to finish, then open the address Render shows for the service.
5. Check `<your address>/api/health`. It should return `{"status":"ok"}`.
6. Register two accounts (a driver and a passenger), publish a ride, request a seat, then use
   **Manual Deploy > Restart service** and confirm the records are still there.

Automatic deploys are off. To release a new version, merge it into `main` and choose
**Manual Deploy > Deploy latest commit**.

If you create the service by hand (**New > Web Service**) instead of from the Blueprint, use the
values below and add the disk on the **Disks** page.

| Setting | Value |
| --- | --- |
| Runtime | Python 3 (version from `.python-version`) |
| Branch | `main` |
| Root directory | leave empty |
| Build command | `pip install -c backend/constraints.txt -e ./backend && npm --prefix frontend ci --include=dev && npm --prefix frontend run build` |
| Start command | `python -m saferide.main --host 0.0.0.0 --port $PORT` |
| Health check path | `/api/health` |
| Disk | mount path `/var/data`, 1 GB |

Keep `-e` in the build command: the server finds the built web app relative to the source code.

### Environment variables

| Variable | Value | Purpose |
| --- | --- | --- |
| `SAFERIDE_ENV` | `production` | Secure cookies, HTTPS and content security headers, no CORS |
| `SAFERIDE_DATA_DIR` | `/var/data` | Where the JSON files live; must equal the disk mount path |
| `SAFERIDE_TIMEZONE` | `Asia/Karachi` | Ride times are local; Render servers run on UTC |
| `NODE_VERSION` | `24.18.1` | Node.js used to build the web app |

No secret key or database address is needed. Render sets `PORT` and `RENDER` itself. On Render the
server **refuses to start** without a disk folder outside the application, instead of saving
records somewhere that will be erased.

### Data on the server

- The disk is only attached to the running service, not to builds, so never seed or migrate data
  in the build command.
- To add demo accounts for a presentation, open the service's **Shell** and run the line below
  with a password of your own. The published demo password is refused on a public server.

  ```bash
  SAFERIDE_SEED_PASSWORD='choose-a-private-one-1' python -m saferide.seed
  ```

- The command-line application works there too: `python -m saferide.cli`.
- Render takes a daily disk snapshot and keeps it for seven days. Restoring replaces the whole disk.
- Anyone who knows the address can register. University emails are not verified.

### Troubleshooting a deploy

| Symptom | Cause and fix |
| --- | --- |
| Log says "No persistent storage" | No disk, or `SAFERIDE_DATA_DIR` differs from its mount path |
| Log says "The web app has not been built" | Use the full build command, then deploy again |
| `npm: command not found` or Vite fails to run | Check the runtime is Python 3 and `NODE_VERSION` is set |
| Health check fails, service never goes live | Read the service log; the start command must use `$PORT` and `0.0.0.0` |
| Records vanish after a deploy | The data folder is not on the disk; check mount path and variable |
| Logged out immediately on your own computer | `SAFERIDE_ENV=production` needs HTTPS; unset it locally |
| "... is damaged and was left unchanged" | Restore a disk snapshot, or move that file aside in the Shell |
| Brief outage during a deploy | Expected: a service with a disk cannot deploy without a restart |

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
