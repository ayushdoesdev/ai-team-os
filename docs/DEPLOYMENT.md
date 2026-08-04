# Production deployment guide

## Target architecture

| Layer | Platform |
|-------|----------|
| Frontend | **Vercel** (Next.js 15) |
| Backend | **Railway** (FastAPI Docker) |
| Database | **Supabase PostgreSQL** (+ pgvector) |
| Storage / Auth | **Supabase** |

## One-time setup

### 1. Supabase

1. Create a project at https://supabase.com
2. Enable the `vector` extension: SQL → `create extension if not exists vector;`
3. Create storage bucket `project-files` (private)
4. Copy Project URL, anon key, service role key, JWT secret, and DB connection strings

### 2. Railway (backend)

1. Create a Railway project → New service from this GitHub repo
2. Set root / Dockerfile to `docker/backend.prod.Dockerfile` (see `railway.toml`)
3. Add variables from `backend/.env.production.example`
4. Set `CORS_ORIGINS` to your Vercel URL
5. Generate a public domain; note the API base URL
6. Create a Railway API token for CI (`RAILWAY_TOKEN`)

### 3. Vercel (frontend)

1. Import the repo → set **Root Directory** to `frontend`
2. Framework: Next.js
3. Add env vars from `frontend/.env.production.example`
4. Set `NEXT_PUBLIC_API_URL` to `https://<railway-domain>/api/v1`
5. Deploy
6. Create a Vercel token + note `VERCEL_ORG_ID` and `VERCEL_PROJECT_ID` for CI

### 4. GitHub Actions secrets

Repository → Settings → Secrets and variables → Actions:

| Secret | Purpose |
|--------|---------|
| `VERCEL_TOKEN` | Vercel deploy |
| `VERCEL_ORG_ID` | Vercel org |
| `VERCEL_PROJECT_ID` | Vercel project |
| `RAILWAY_TOKEN` | Railway deploy |
| `RAILWAY_PROJECT_ID` | Railway project |
| `RAILWAY_SERVICE_ID` | Railway API service |
| `NEXT_PUBLIC_API_URL` | Smoke tests + frontend build |
| `NEXT_PUBLIC_APP_URL` | Frontend public URL |
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anon |

On merge to `main`, `.github/workflows/deploy.yml` runs CI then deploys.

## Local production smoke

```bash
# Backend
cd backend && uvicorn app.main:app --port 8000
curl -s localhost:8000/health
curl -s localhost:8000/health/ready

# Frontend
cd frontend && NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1 npm run build && npm run start
```

## Self-host alternative

```bash
cp .env.production.example .env.production
# fill values
docker compose -f docker-compose.prod.yml up --build -d
```
