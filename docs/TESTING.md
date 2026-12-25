# Testing

## Strategy

| Level | Tool | What it covers |
| --- | --- | --- |
| Python unit and service | pytest | Domain rules, services, storage, concurrency, seed, showcase |
| Database storage | pytest with an embedded PostgreSQL server | Persistence, concurrency, reconnection, Vercel start-up |
| Deployment | pytest | Production settings, storage safety, restarts, headers, health check |
| API | pytest with FastAPI `TestClient` | Flows, status codes, roles, privacy, CSRF, static serving |
| CLI | pytest with scripted input | Driver and passenger sessions through the real menus |
| Components | Vitest, React Testing Library | Forms, validation, auth state, roles, loading and error states |
| Browser | Playwright (Chromium) | Real workflows against a real server with temporary data |
| Static | Ruff, mypy (strict), TypeScript, ESLint | Style, types, common mistakes |

Tests use a temporary data directory and a controllable clock. Python tests lower the PBKDF2 work
factor for speed; a separate test checks the production default. Browser tests run three times,
at desktop (1280 px), tablet (820 px) and mobile (390 px) widths.

## Results

Recorded on 14 December 2026 on Windows 11 with Python 3.12.0 and Node.js 24.18.1.

| Check | Result |
| --- | --- |
| `pytest` | 120 passed |
| Python statement coverage | 95% |
| `ruff check`, `ruff format --check` | passed |
| `mypy` (strict) | no issues in 45 source files |
| `npm test` | 18 passed |
| `npm run typecheck`, `npm run lint` | passed |
| `npm run build` | succeeded |
| Playwright | 9 passed (3 scenarios × 3 widths); 18 of 18 when repeated twice |
| `npm audit` | 0 vulnerabilities |

### Production rehearsal

The `render.yaml` build and start commands were run on Linux in Docker (Python 3.12, Node.js
24.18.1) with a volume at `/var/data` and Render's environment variables. This is a rehearsal,
not a Render deployment.

| Check | Result |
| --- | --- |
| Start without a disk | refused with a clear message |
| Browser workflows against the container | 9 passed |
| Records after a restart and after replacing the container | byte-for-byte unchanged |
| Content Security Policy violations on 19 pages | none |
| Demo seed with the published password | refused |

### Vercel rehearsal

`vercel build` was run on Linux in Docker. The resulting Python function, with only its bundled
dependencies, was served beside the built web app against a PostgreSQL 16 container. A small
script stood in for Vercel's router, so this does not prove the routing on Vercel itself.

| Check | Result |
| --- | --- |
| `vercel build` | succeeded |
| Browser workflows | 9 passed |
| Records after restarting the app and the database | unchanged |
| Content Security Policy violations on 19 pages | none |

The database tests need the extra `pip install -e ".[dev,postgres-tests]"`; without it they are
skipped.

The only warning seen is a deprecation notice from Starlette's test client about `httpx`; it
does not affect the application.

## Defects found by testing and fixed

| Found by | Defect | Fix |
| --- | --- | --- |
| Component test | Login could leave the app showing the signed-out state | Keep the session query when clearing cached data |
| Browser test | A success message (and redirect) was lost if the clicked button disappeared | Do not delay mutation callbacks until refetching finishes |
| Browser test | Password change raced its own redirect | Let the route guard redirect |
| Production rehearsal | Form validation probed `eval`, which the security policy blocks | Turn off Zod's compiled mode |
| Visual review | Large prices and times had gaps around `.` and `:` | No fixed-width digits on display figures |
| Visual review | Search results highlighted "Dashboard" | Map those pages to "Find rides" |
| Visual review | A booked ride showed the price of an extra seat | Show the passenger's own share |

## Not tested

- Browsers other than Chromium, and physical phones or tablets.
- Screen readers. Labels, focus styles and keyboard-operable components are in place, but no
  accessibility audit was done.
- Load or performance testing.
- macOS, and Linux apart from the production rehearsal.
- A live Vercel or Render deployment, or Neon itself.

## Running the tests

See the commands in the [README](../README.md#testing). `npm run test:e2e` builds the frontend
first and starts its own server using `backend/.venv`. Set `SAFERIDE_PYTHON` to use a different
interpreter.

Regenerate screenshots with `node e2e/screenshots.mjs <url> ../docs/screenshots` against a server
that has demo data.
