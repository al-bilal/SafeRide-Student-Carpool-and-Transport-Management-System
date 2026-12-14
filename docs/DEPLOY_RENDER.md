# Deploying to Render

SafeRide runs as **one free Render Web Service**: FastAPI serves both `/api` and the built React
app, so there is no separate frontend service, no API address to configure and no CORS to open.
The settings are in [`render.yaml`](../render.yaml).

> **Records are temporary.** A free service has no persistent disk. Every account, ride and
> booking is erased when the service restarts, redeploys, or sleeps after 15 minutes without
> visitors. Demo data is recreated at each start; anything you add yourself is not.

Other [free-plan limits](https://render.com/docs/free): the first visit after a sleep takes about a
minute, the processor is small so signing in is slow, there is no Shell, and Render may restart
the service at any time.

## Steps in the Render Dashboard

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

## Environment variables

| Variable | Value | Purpose |
| --- | --- | --- |
| `SAFERIDE_ENV` | `production` | Secure cookies, HTTPS and content security headers, no CORS |
| `SAFERIDE_TEMPORARY_STORAGE` | `true` | Allow running without a disk |
| `SAFERIDE_DATA_DIR` | `/tmp/saferide-data` | Where the JSON files live |
| `SAFERIDE_SEED_PASSWORD` | your own | Recreate demo accounts at start-up; the published password is refused |
| `SAFERIDE_TIMEZONE` | `Asia/Karachi` | Ride times are local; Render servers run on UTC |
| `NODE_VERSION` | `24.18.1` | Node.js used to build the web app |

No secret key or database address is needed. Render sets `PORT` and `RENDER` itself.

## Keeping records permanently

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

## Troubleshooting a deploy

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
