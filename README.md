# AV Quality Ops Hub

AV Quality Ops Hub is a full-stack platform for software quality operations in autonomous driving programs. It supports issue triage, scenario and dataset QA, SOP management, and AI-assisted event summarization.

## Realism features

- Lifecycle guardrails: Triage status transitions are validated (for example, no direct new -> resolved jump).
- SLA visibility: Events include policy due timestamps with dashboard counts for breached open issues.
- Ops provenance: Events track source type, vendor name, assignee team, evidence links, and confidence score.
- Resolution traceability: Resolved events record resolved-at timestamps for workflow auditability.

## Tech stack

- Frontend: React + Vite
- Backend: FastAPI + SQLAlchemy
- Database: PostgreSQL
- Optional AI service: OpenAI API (fallback heuristic when API key is absent)
- Deployment target: Railway (single app service + PostgreSQL)

## Project structure

- frontend: React web app
- backend: FastAPI API and data model
- Dockerfile: single-container production image (builds React and serves it via FastAPI)
- docker-compose.yml: local PostgreSQL + app stack

## Local development

### 1) Environment

1. Copy .env.example to .env.
2. Update values if needed.

### 2) Run database

```bash
docker compose up -d postgres
```

### 3) Run backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 4) Run frontend (React)

```bash
cd frontend
npm install
npm run dev
```

Frontend (React dev): http://localhost:5173
Backend API: http://localhost:8000
API docs: http://localhost:8000/docs

Note: Running only the backend without a built frontend/dist will return a guidance message at /. This is expected in local dev.

## Docker run (single app service)

```bash
docker compose up --build
```

This starts:
- app service on port 8000
- postgres on port 55432

## Railway deployment

### Recommended deployment model

- Service 1: App service built from this repository using Dockerfile
- Service 2: PostgreSQL provisioned by Railway

### Required env vars for app service

- APP_ENV=production
- DATABASE_URL=<Railway Postgres URL in SQLAlchemy format>
- CORS_ORIGINS=<your frontend origins, or * if same-origin only>
- OPENAI_API_KEY=<optional>
- OPENAI_MODEL=gpt-4o-mini

### Notes

- Dockerfile compiles the React frontend and serves compiled assets via FastAPI.
- If OPENAI_API_KEY is not set, AI endpoint uses a deterministic heuristic fallback.

## API highlights

- GET /api/events
- PATCH /api/events/{event_id}
- POST /api/events/{event_id}/notes
- POST /api/events/{event_id}/reviews
- GET /api/dashboard
- GET /api/sops
- POST /api/sops
- PATCH /api/sops/{sop_id}
- POST /api/ai/summarize
