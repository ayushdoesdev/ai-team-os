# AI Team OS

**Hire an AI team. Ship real work.**

AI Team OS is a production-ready SaaS workspace where users create AI employees — Software Engineer, Designer, QA, Product Manager, Researcher, Marketing Manager, Content Writer — that collaborate on projects through chat, kanban, files, and RAG-grounded answers.

![Dashboard](docs/screenshots/02-dashboard.png)

---

## Overview

AI Team OS gives product teams a multi-agent operating system:

- Create workspaces and projects
- Assign tasks on a drag-and-drop kanban board
- Chat with specialized AI employees (solo or orchestrated)
- Upload documents for Retrieval-Augmented Generation (RAG)
- Import GitHub documentation into the knowledge base
- Track analytics, notifications, roles, and billing-ready plans

The monorepo is portfolio-quality and deployment-ready: FastAPI + PostgreSQL/pgvector backend, Next.js 15 frontend, Docker Compose, CI, OpenAPI docs, and tests.

---

## Architecture

```text
┌──────────────────┐          ┌─────────────────────┐
│  Next.js 15 App  │  HTTPS   │  FastAPI (Python)   │
│  Vercel / Docker │ ───────► │  Railway / Docker   │
└──────────────────┘          └──────────┬──────────┘
                                         │
              ┌──────────────────────────┼──────────────────────────┐
              ▼                          ▼                          ▼
       ┌─────────────┐          ┌────────────────┐          ┌──────────────┐
       │ PostgreSQL  │          │ OpenAI         │          │ Supabase     │
       │ + pgvector  │          │ Responses API  │          │ Auth/Storage │
       └─────────────┘          │ + Embeddings   │          └──────────────┘
                                └────────────────┘
```

See [docs/architecture/overview.md](docs/architecture/overview.md) for layering, auth, and orchestration details.

---

## Features

| Area | Capabilities |
|------|--------------|
| **Auth** | Signup, login, password reset, Supabase OAuth-ready |
| **Dashboard** | Workspace overview, agents on duty, notifications |
| **Projects** | Create/manage projects with status & GitHub repo link |
| **Kanban** | Drag-and-drop columns with priorities & agent assignees |
| **AI Chat** | Multi-agent conversations, orchestration toggle, history |
| **AI Employees** | 7 specialized agents with prompts, tools, and memory |
| **RAG** | PDF / MD / DOCX / TXT upload → chunk → embed → retrieve |
| **GitHub** | OAuth connect + docs import into RAG |
| **Files** | Drag & drop uploads (local or Supabase Storage) |
| **Search** | Projects, tasks, and agents |
| **Analytics** | Task distribution, message volume, document counts |
| **Notifications** | Task, agent reply, and system events |
| **Settings** | Profile, dark mode, GitHub, billing stubs, RBAC notes |
| **Billing** | Free / Pro / Team / Enterprise architecture (Stripe-ready) |
| **Mobile** | Responsive app shell and pages |

---

## Tech stack

**Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS v4, shadcn-style Radix UI, React Query, Zustand, Framer Motion, dnd-kit, Recharts, next-themes, Supabase JS

**Backend:** FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic, structlog, OpenAI SDK, pgvector, pypdf / python-docx

**Data & infra:** PostgreSQL 16 + pgvector, Redis, Docker Compose, GitHub Actions CI

**Deploy targets:** Vercel (frontend) · Railway (backend) · Supabase (auth/storage)

---

## Folder structure

```text
.
├── frontend/                 # Next.js 15 application
│   └── src/
│       ├── app/              # App Router pages
│       ├── components/       # UI + layout
│       ├── lib/              # API client, demo data, supabase
│       ├── stores/           # Zustand auth store
│       └── types/
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── api/v1/           # REST routes + OpenAPI
│   │   ├── agents/           # Catalog + orchestration runtime
│   │   ├── core/             # Config, security, deps
│   │   ├── domain/           # Enums + Pydantic schemas
│   │   ├── infrastructure/   # DB, repos, storage, GitHub
│   │   ├── rag/              # Parse, chunk, embed, retrieve
│   │   └── services/         # Application use-cases
│   ├── alembic/              # Migrations (pgvector)
│   └── tests/
├── docker-compose.yml        # One-command full stack
├── docker/                   # Dockerfiles
├── docs/                     # Architecture + screenshots
├── scripts/                  # Dev helpers + screenshot capture
└── .github/workflows/        # CI
```

---

## Screenshots

> Captured from the running app in demo mode. Replace anytime with `node scripts/capture-screenshots.cjs`.

### Login
![Login](docs/screenshots/01-login.png)

### Dashboard
![Dashboard](docs/screenshots/02-dashboard.png)

### Project page
![Project](docs/screenshots/03-project.png)

### Kanban
![Kanban](docs/screenshots/04-kanban.png)

### AI Chat
![Chat](docs/screenshots/05-chat.png)

### Settings
![Settings](docs/screenshots/06-settings.png)

### Mobile view
![Mobile](docs/screenshots/07-mobile.png)

---

## Quick start (one Docker command)

```bash
git clone <your-repo-url> ai-team-os
cd ai-team-os
cp .env.example .env   # optional — compose has safe defaults
docker compose up --build
```

That starts **Postgres + pgvector**, **Redis**, the **FastAPI** backend, and the **Next.js** frontend.

| Service | URL |
|---------|-----|
| App | http://localhost:3000 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

Open `/login` → **Continue with demo workspace** (or sign up against the API).

Equivalent helper:

```bash
chmod +x scripts/docker-up.sh
./scripts/docker-up.sh
```

Stop everything:

```bash
docker compose down
```

---

## Installation (local, without full Docker stack)

### Prerequisites

- Node.js 22+
- Python 3.12+
- Docker (for Postgres + pgvector at minimum)

### 1. Clone & env

```bash
git clone <your-repo-url> ai-team-os
cd ai-team-os
cp .env.example .env
```

### 2. Database only

```bash
docker compose up -d db redis
```

### 3. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 4. Frontend

```bash
cd frontend
npm ci
npm run dev
```

App: [http://localhost:3000](http://localhost:3000)

**Demo mode:** open `/login` → **Continue with demo workspace** (works without the API).

---

## Environment variables

See [`.env.example`](.env.example). Important keys:

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | JWT signing |
| `DATABASE_URL` | Async SQLAlchemy (`postgresql+asyncpg://…`) |
| `DATABASE_URL_SYNC` | Alembic sync URL |
| `OPENAI_API_KEY` | Responses API + embeddings (offline stubs if empty) |
| `SUPABASE_URL` / keys | Auth + Storage |
| `GITHUB_CLIENT_ID` / `SECRET` | GitHub OAuth + docs import |
| `STRIPE_*` | Billing checkout |
| `NEXT_PUBLIC_API_URL` | Frontend → API base |
| `NEXT_PUBLIC_DEMO_MODE` | Force demo data on frontend |

---

## Docker setup

**Single command (recommended):**

```bash
docker compose up --build
```

Optional env file (API keys, secrets):

```bash
cp .env.example .env
```

Services:

| Service | Port | Image / build |
|---------|------|---------------|
| `web` | 3000 | `docker/frontend.dev.Dockerfile` |
| `api` | 8000 | `docker/backend.Dockerfile` (auto-migrates) |
| `db` | 5432 | `pgvector/pgvector:pg16` |
| `redis` | 6379 | `redis:7-alpine` |

Production-style frontend image: `docker/frontend.Dockerfile` (standalone Next.js).

---

## Running locally (quick)

1. `docker compose up -d db`
2. Backend: `uvicorn app.main:app --reload` (from `backend/` with venv)
3. Frontend: `npm run dev` (from `frontend/`)
4. Visit `/login` or use **Continue with demo workspace**

Without OpenAI keys, agents respond with structured offline stubs; embeddings use deterministic local vectors so RAG still runs end-to-end.

---

## Deployment

Full guide: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

### Architecture

- **Frontend** → Vercel (`frontend/`, `vercel.json`)
- **Backend** → Railway (`docker/backend.prod.Dockerfile`, `railway.toml`)
- **Database / Storage / Auth** → Supabase

### Frontend (Vercel)

1. Import repo → Root Directory = `frontend`
2. Env from `frontend/.env.production.example`
3. Set `NEXT_PUBLIC_API_URL` to your Railway API URL (`…/api/v1`)
4. Deploy (or merge to `main` with GitHub Actions secrets)

### Backend (Railway)

1. New service from this repo using `docker/backend.prod.Dockerfile`
2. Env from `backend/.env.production.example`
3. Point `DATABASE_URL*` at Supabase Postgres (enable `vector`)
4. Set `CORS_ORIGINS` to the Vercel URL
5. Health checks: `/health` and `/health/ready`

### Supabase

- Enable Email + OAuth providers
- `create extension if not exists vector;`
- Create storage bucket `project-files`
- Copy URL, anon key, service role, JWT secret

### CI/CD

- `.github/workflows/ci.yml` — lint, test, build on PR/push
- `.github/workflows/deploy.yml` — deploy to Vercel + Railway on merge to `main`

Required GitHub secrets are listed in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

---

## API documentation

Interactive OpenAPI UI:

- Swagger: `/docs`
- ReDoc: `/redoc`
- Schema: `/openapi.json`

Primary route groups under `/api/v1`:

- `/auth` · `/users` · `/workspaces` · `/projects` · `/tasks`
- `/agents` · `/chat` · `/documents` · `/notifications`
- `/analytics` · `/search` · `/billing` · `/github`

---

## Testing

```bash
# Backend unit tests
cd backend && source .venv/bin/activate
PYTHONPATH=. pytest tests/unit -q

# Frontend
cd frontend
npm run lint
npm run typecheck
npm run build
```

Integration tests: set `RUN_INTEGRATION_TESTS=1` with a live database.

CI runs on every push/PR via [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## Roadmap

- [ ] Streaming SSE for agent replies
- [ ] Real-time presence (Redis / WebSockets)
- [ ] Agent tool execution sandbox
- [ ] Workspace invites + email notifications
- [ ] Stripe Customer Portal
- [ ] Evaluation harness for RAG quality
- [ ] Mobile native shell (Expo)

---

## Contributing

See [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).

1. Fork → feature branch
2. Keep PRs focused; add tests
3. Run lint + unit tests
4. Open a PR with a clear description

---

## License

MIT License — see [LICENSE](LICENSE).

---

## Future improvements

- Stronger PydanticAI / Agents SDK tool graphs
- Hybrid search (BM25 + vectors)
- Per-agent evaluation dashboards
- SOC2-oriented audit logging
- Multi-region deployments

---

Built as an open-source, enterprise-quality reference for collaborative AI employee workspaces.
