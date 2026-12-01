# Security Log Analyzer

A web application for security analysts. It ingests Linux `auth.log`/syslog, Apache/Nginx access logs and JSON logs, normalizes every line into one event schema, runs five sliding-window detection rules, maps each alert to a MITRE ATT&CK technique and tracks alert triage.

Software Engineering and Testing (UCS503) project, Thapar Institute of Engineering and Technology, Patiala.

## Features

| ID | Requirement | Where |
|---|---|---|
| FR-1 | Login with JWT; Admin and Analyst roles | `backend/app/security.py`, `routers.py` |
| FR-2 | Upload auth.log/syslog, Apache/Nginx and JSON logs (10 MB limit) | `POST /api/logs/upload` |
| FR-3 | Automatic format detection with regular expressions | `parsers.detect_format` |
| FR-4 | Normalization into one schema (time, host, process, event type, outcome, IP, user, HTTP fields) | `parsers.py`, `models.Event` |
| FR-5 | Five sliding-window rules: brute force, password spraying, 401/403/404 scan, suspicious sudo, login success after failures | `detection.py` |
| FR-6 | Explainable alerts with the raw log lines as evidence and a recommended response | `services.py`, alert page |
| FR-7 | Each rule mapped to a MITRE ATT&CK technique (T1110.001, T1110.003, T1595.003, T1548.003, T1078) | `seed.py` |
| FR-8 | Triage workflow NEW → INVESTIGATING → RESOLVED, or → FALSE_POSITIVE | `triage.py` |

An attack simulator (Upload page) generates realistic logs that trigger every rule, for demos and testing.

## Stack

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2, PostgreSQL 18 (SQLite works for quick local runs), bcrypt, PyJWT
- **Frontend:** React 18, React Router, Vite, Tailwind CSS
- **Tests:** pytest (unit, integration and API tests)
- **Deployment:** Dockerfile and docker-compose.yml (PostgreSQL + app)

## Run with Docker

```bash
cp .env.example .env        # then set the three passwords/secrets
docker compose up --build
```

Open http://localhost:8000 and sign in with `ADMIN_USERNAME` / `ADMIN_PASSWORD`.

## Run without Docker

```bash
# backend
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # Linux/macOS: .venv/bin/pip
cp .env.example .env                                # set DATABASE_URL, JWT_SECRET, ADMIN_PASSWORD
.venv/Scripts/python -m uvicorn app.main:app --port 8000

# frontend (separate terminal)
cd frontend
npm install
npm run build          # FastAPI then serves the console at http://localhost:8000
# or: npm run dev      # hot-reload console at http://localhost:5173, API proxied to :8000
```

Without `DATABASE_URL` the backend uses a local SQLite file, so PostgreSQL is optional for a quick try.

## Tests

```bash
cd backend
.venv/Scripts/python -m pytest -v
```

Tests use `TEST_DATABASE_URL` (PostgreSQL) when it is set, otherwise a temporary SQLite file.
`tests/test_brute_force_severity.py` holds the white-box (basis path) and black-box (equivalence partitioning and boundary value) tests used in the report.

## API

Interactive documentation is at http://localhost:8000/docs once the server runs.

| Method | Path | Role |
|---|---|---|
| POST | `/api/auth/login` | anyone |
| GET | `/api/auth/me` | signed in |
| GET, POST, PATCH | `/api/users` | admin |
| POST | `/api/logs/upload`, `/api/simulator/{auth,web}` | signed in |
| GET | `/api/logs`, `/api/events`, `/api/alerts`, `/api/alerts/{id}`, `/api/dashboard` | signed in |
| PATCH | `/api/alerts/{id}` (status, notes) | signed in |
| PATCH | `/api/rules/{id}` (threshold, window, enabled) | admin |
| DELETE | `/api/logs/{id}` | admin |

## Project layout

```
backend/app/      FastAPI app: models, parsers, detection rules, triage, routes
backend/tests/    pytest suite
frontend/src/     React console (pages/ holds one file per screen)
Dockerfile        builds the console and the API into one image
docker-compose.yml  PostgreSQL + app
```

## Team

Gavisht Singh, Kartikeya Khullar, Nishant Bimra.
