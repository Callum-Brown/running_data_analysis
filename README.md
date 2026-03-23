# Strava Analysis Webapp

React + FastAPI + Postgres. Fetch Strava activities via OAuth, store them, and visualize monthly distance.

## Prereqs

- Python 3.10+
- Node.js 18+
- Postgres (via Docker Compose or locally)

## Setup

1. Start Postgres
   - `docker compose up -d`
2. Configure environment for the backend
   - Create `backend/.env` and set the variables shown in `backend/.env.example`
3. Backend
   - `cd backend`
   - `python3 -m venv .venv`
   - `source .venv/bin/activate`
   - `pip install -r requirements.txt`
   - `uvicorn app.main:app --reload --port 8000`
4. Frontend
   - `cd frontend`
   - `npm install`
   - `npm run dev` (Vite runs on `http://localhost:5173`)

## Usage

- Open the frontend.
- Click **Connect to Strava**.
- After authentication, click **Sync activities**.
- Monthly distance chart appears.

