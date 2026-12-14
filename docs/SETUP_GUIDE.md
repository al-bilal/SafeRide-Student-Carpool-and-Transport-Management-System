# Setup guide

## Windows with VS Code

1. Install [Python 3.12+](https://www.python.org/downloads/) (tick "Add to PATH"),
   [Node.js 22+](https://nodejs.org/), [Git](https://git-scm.com/) and VS Code with the Python
   extension.
2. Clone and open the project:

   ```powershell
   git clone https://github.com/muhammadmilhan97/SafeRide-Student-Carpool-and-Transport-Management-System.git
   cd SafeRide-Student-Carpool-and-Transport-Management-System
   code .
   ```

3. In the VS Code terminal, set up Python:

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python -m pip install -e ".[dev]"
   ```

   These commands call the virtual environment's Python directly, so you do not need to change
   PowerShell's script execution policy. In VS Code choose *Python: Select Interpreter* and pick
   `backend\.venv`.

4. Build the web app:

   ```powershell
   cd ..\frontend
   npm ci
   npm run build
   ```

5. Optionally add demo data, then start:

   ```powershell
   cd ..\backend
   .\.venv\Scripts\python -m saferide.seed
   .\.venv\Scripts\python -m saferide.main
   ```

6. Browse to <http://127.0.0.1:8000>.

## Linux or macOS

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
cd ../frontend && npm ci && npm run build
cd ../backend && .venv/bin/python -m saferide.seed && .venv/bin/python -m saferide.main
```

## Development mode

Run the API with reload in one terminal and Vite in another:

```powershell
.\.venv\Scripts\python -m saferide.main --reload     # in backend
npm run dev                                          # in frontend, http://localhost:5173
```

## Settings

Environment variables, all optional (see `.env.example`; the file is not loaded automatically):

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAFERIDE_DATA_DIR` | `<repository>/data` | Where the JSON files live |
| `SAFERIDE_CORS_ORIGINS` | the Vite dev addresses | Allowed browser origins |
| `SAFERIDE_COOKIE_SECURE` | `false` (`true` in production) | Send the session cookie over HTTPS only |
| `SAFERIDE_ENV` | development | `production` turns on the stricter server settings |
| `SAFERIDE_TIMEZONE` | the computer's zone (`Asia/Karachi` in production) | Zone of ride times |
| `SAFERIDE_TEMPORARY_STORAGE` | off | `true` lets Render run without a disk; records are lost on restart |
| `SAFERIDE_SEED_PASSWORD` | none | Password of demo accounts; on temporary storage they are recreated at start-up |
| `SAFERIDE_DATABASE_URL` | none | Keep records in PostgreSQL instead of files. `DATABASE_URL` is read only in production |
| `PORT` | `8000` | Port of the web server |
| `SAFERIDE_API_URL` | `http://127.0.0.1:8000` | Where the Vite dev server forwards `/api` |

```powershell
$env:SAFERIDE_DATA_DIR = "D:\saferide-data"
```

For a public server see [Deploying to Vercel](../README.md#deploying-to-vercel-with-neon) or
[Deploying to Render](DEPLOY_RENDER.md).

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Browser shows JSON "Not Found" at `/` | Run `npm run build` in `frontend`, then restart the server |
| Port 8000 is in use | `python -m saferide.main --port 8001` |
| "... is damaged and was left unchanged" | Restore that JSON file from a copy, or move it away to start that collection again |
| Start completely fresh | Stop the server and move the `data` folder's JSON files elsewhere |
| Seed reports accounts already exist | Demo data is already there; nothing was changed |
