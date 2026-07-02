# Poultry Farm Management — Multi-Tenant Logging & Feed Costing

Shed-wise daily logging and feed-cost analytics, supporting **multiple farm
owners**, each with their own sheds and workers. Workers log in with a PIN
and can only submit logs for the sheds they're assigned to.

## What's new in this version

- **Owner accounts** — each signup creates an isolated farm (email + password login).
- **Workers** — owners create workers (name + PIN), assign them to one or more sheds.
  Workers log in with the farm's shared code + their PIN, and only see their
  assigned sheds. Every log is stamped with which worker submitted it.
- **Auth** — JWT-based, works for both owner and worker sessions.

## Project structure

```
backend/    FastAPI + SQLAlchemy + Pydantic
frontend/   React (Vite) + Tailwind CSS
```

---

## Local development

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Runs at `http://localhost:8000`. Docs at `http://localhost:8000/docs`.
Uses local SQLite by default — no setup needed.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Copy `.env.example` to `.env` if your API isn't on `http://localhost:8000`.

---

## Deploying the backend to Render

**Files added for this:** `backend/render.yaml`, `backend/runtime.txt`, `backend/.env.example`

1. Push this repo to GitHub.
2. In Render: **New → Blueprint**, point it at your repo. Render will read
   `backend/render.yaml` automatically and configure the service (root
   directory, build command, start command).
   - If you'd rather set it up manually instead of using the blueprint:
     **New → Web Service** → root directory `backend` → build command
     `pip install -r requirements.txt` → start command
     `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. **Add a Postgres database** (Render → New → PostgreSQL, free tier is fine)
   and copy its "Internal Connection String" into the `DATABASE_URL`
   environment variable on the web service.
   ⚠️ Render's web service filesystem is ephemeral — if you leave `DATABASE_URL`
   unset, it falls back to local SQLite, which gets wiped on every redeploy.
   Use Postgres for anything real.
4. Set these environment variables on the Render service (Dashboard → Environment):
   - `DATABASE_URL` — your Postgres connection string
   - `JWT_SECRET_KEY` — a long random string (e.g. `openssl rand -hex 32`)
   - `ALLOWED_ORIGINS` — your Vercel frontend URL, added after step below (comma-separated if more than one)
5. Deploy. Your API will be live at `https://<your-service-name>.onrender.com`.

## Deploying the frontend to Vercel

**Files added for this:** `frontend/vercel.json`, `frontend/.env.example`

1. In Vercel: **Add New → Project**, import the same repo, set **Root Directory**
   to `frontend`. Vercel auto-detects Vite; `vercel.json` handles SPA routing
   so refreshing on a non-root route doesn't 404.
2. Set the environment variable in Vercel (Project → Settings → Environment Variables):
   - `VITE_API_BASE_URL` = your Render URL, e.g. `https://poultry-farm-api.onrender.com`
3. Deploy. Vercel gives you a URL like `https://your-app.vercel.app`.
4. **Go back to Render** and set `ALLOWED_ORIGINS` to that Vercel URL, then
   redeploy the backend (CORS must explicitly allow it in production).

That's the full loop: Render serves the API, Vercel serves the React app,
and they're wired together with `VITE_API_BASE_URL` (frontend → backend) and
`ALLOWED_ORIGINS` (backend allowing the frontend's origin).

---

## Key endpoints

| Method | Path                        | Access         | Purpose                                    |
|--------|-----------------------------|----------------|---------------------------------------------|
| POST   | `/auth/owner/signup`        | Public         | Create a farm account, seeds 3 sheds        |
| POST   | `/auth/owner/login`         | Public         | Owner login                                 |
| POST   | `/auth/worker/login`        | Public         | Worker login (farm code + worker id + PIN)  |
| GET    | `/workers/public/{code}`    | Public         | List worker names for the login picker      |
| POST   | `/workers`                  | Owner          | Create a worker, assign sheds               |
| PUT    | `/workers/{id}/sheds`       | Owner          | Update a worker's shed assignments          |
| DELETE | `/workers/{id}`             | Owner          | Deactivate a worker                         |
| GET    | `/sheds`                    | Owner/Worker   | List sheds (worker sees only assigned ones) |
| POST   | `/shed-logs`                | Owner/Worker   | Create/update a shed's daily log (upsert)   |
| POST   | `/feed-purchases`           | Owner/Worker   | Record a feed procurement                   |
| GET    | `/analytics/cost-per-egg`   | Owner only     | Avg cost/egg over a date range (aggregated) |

## Notes

- `POST /shed-logs` upserts on `(shed_id, log_date)` — resubmitting the same
  day corrects that day's counts. Workers can only post to sheds they're
  assigned to (enforced server-side, not just hidden in the UI).
- Analytics is owner-only; workers don't see farm-wide costs.
- Cost-per-egg uses two aggregate SQL queries (one `GROUP BY` per shed, one
  scalar `SUM` for feed cost) rather than iterating rows in Python.
- The JWT secret and CORS origins default to permissive local-dev values —
  **you must override both in production** (see `.env.example` files).
