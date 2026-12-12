# MailPilot — AI Email & Action Intelligence Agent

MailPilot connects to Gmail, reads email conversations, and turns them into
actionable intelligence:

1. Reads email conversations (Gmail threads).
2. Summarizes lengthy email threads.
3. Extracts action items and deadlines.
4. Identifies unanswered client requests.
5. Categorizes emails by urgency (critical / high / medium / low).
6. Creates a daily action dashboard.
7. Lets you **approve actions before** tasks are created or responses are sent.

## Tech stack

| Layer | Tech |
|---|---|
| Frontend | React 18 + Vite (react-router) |
| Backend | Python FastAPI + SQLAlchemy |
| AI | OpenAI-compatible API (Kimi key via corporate LiteLLM gateway, model `corp-chat-max`) |
| Mail | Gmail API (OAuth) with a built-in **demo mailbox** (mock mode) |
| Database | PostgreSQL (docker-compose) — SQLite fallback for local dev |
| Background jobs | RQ + Redis (docker-compose) — in-process worker fallback |

## Quick start (no extra services needed)

Everything runs locally with the built-in demo mailbox:

```bash
# 1. Backend
cd backend
python -m venv .venv .venv\Scripts\activate        # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python run.py                 # API on http://localhost:8000

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev                   # UI on http://localhost:5173
```

Open http://localhost:5173 — the demo mailbox is seeded automatically on
backend startup, and each thread is analyzed by the AI in the background.

The demo mailbox contains 5 realistic conversations, including the 15-email
**Project Atlas** thread (client chasing a delayed API-integration delivery)
from the product brief.

## Using PostgreSQL + Redis (production path)

```bash
docker compose up -d          # starts postgres:16 + redis:7
```

Then in `.env`:

```
DATABASE_URL=postgresql+psycopg://mailpilot:mailpilot@localhost:5432/mailpilot
REDIS_URL=redis://localhost:6379/0
```

Background jobs then run through RQ. Either keep the built-in in-process
dispatch (it uses Redis when available and transparently falls back) or run a
dedicated worker: `python worker.py`.

## Connecting a real Gmail account

1. Create a Google Cloud project, enable the **Gmail API**.
2. Create an **OAuth client ID** (desktop or web app) with redirect URI
   `http://localhost:8000/api/auth/gmail/callback`.
3. In `.env`:

   ```
   GMAIL_MOCK=false
   GMAIL_CLIENT_ID=...
   GMAIL_CLIENT_SECRET=...
   ```

4. Restart the backend, open the app and use **Settings → Connect Gmail**.
   Tokens are stored in the database and refreshed automatically.

## Configuration (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./mailpilot.db` | DB connection string |
| `REDIS_URL` | *(empty → in-process jobs)* | Redis for RQ |
| `AI_API_BASE` | corporate LiteLLM gateway | OpenAI-compatible base URL |
| `AI_API_KEY` | — | Kimi / gateway API key |
| `AI_MODEL` | `corp-chat-max` | Chat model |
| `GMAIL_MOCK` | `true` | Demo mailbox vs real Gmail |
| `SYNC_WINDOW_DAYS` | `30` | How far back a sync looks |

## API overview

- `GET /api/health` — liveness
- `GET /api/auth/status` — Gmail connection state
- `POST /api/sync` — pull recent threads, queue analyses
- `GET /api/threads` — list/filter threads
- `GET /api/threads/{id}` — thread + messages + analysis + replies
- `POST /api/threads/{id}/analyze` — queue AI analysis
- `POST /api/threads/{id}/reply/generate` — queue AI reply draft
- `PUT /api/responses/{id}` — edit a draft
- `POST /api/responses/{id}/approve` — **approve & send**
- `GET /api/actions` — extracted action items
- `POST /api/actions/{id}/approve` — approve → creates a task
- `POST /api/actions/{id}/dismiss`
- `GET /api/tasks`, `PATCH /api/tasks/{id}`
- `GET /api/dashboard` — daily action dashboard
- `GET /api/jobs` — background job status

## Project layout

```
backend/
  app/
    main.py            # FastAPI app, startup seeding
    config.py          # settings (.env)
    database.py        # SQLAlchemy engine/session
    models.py          # ORM: users, threads, messages, analyses, actions, tasks, responses, jobs
    schemas.py         # Pydantic API schemas
    ai/                # client (OpenAI-compatible), prompts, analyzer
    gmail/             # oauth, service (real + mock), mock mailbox
    jobs/              # RQ/in-process dispatcher + task implementations
    api/               # routers: auth, threads, actions, responses, dashboard
frontend/
  src/
    App.jsx            # routes
    api.js             # API client + job polling
    components/        # Dashboard, Threads, ThreadDetail, Tasks, Settings
docker-compose.yml     # postgres + redis
```

## Notes

- Nothing is sent to Gmail until you explicitly click **Approve & send**.
- Re-analysis is available per thread (⟳ Re-analyze); sync automatically
  re-analyzes threads with new messages.
- The AI layer is model-agnostic: point `AI_API_BASE`/`AI_MODEL` at any
  OpenAI-compatible endpoint (Moonshot `https://api.moonshot.ai/v1`,
  LiteLLM, vLLM, …).
