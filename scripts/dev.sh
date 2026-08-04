#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> Copying env if missing"
if [[ ! -f "$ROOT/.env" ]]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "Created .env from .env.example"
fi

echo "==> Starting Postgres + Redis via Docker Compose"
docker compose -f "$ROOT/docker/docker-compose.yml" up -d db redis

echo "==> Waiting for Postgres"
for i in {1..30}; do
  if docker exec aiteamos-db pg_isready -U aiteamos -d aiteamos >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

echo "==> Backend deps + migrations"
cd "$ROOT/backend"
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
export $(grep -v '^#' "$ROOT/.env" | xargs)
alembic upgrade head

echo "==> Starting API on :8000"
uvicorn app.main:app --reload --port 8000 &
API_PID=$!

echo "==> Installing frontend dependencies"
cd "$ROOT/frontend"
if [[ ! -d node_modules/next ]]; then
  echo "node_modules missing or incomplete — running npm ci"
  npm ci
else
  npm install
fi

if [[ ! -x node_modules/.bin/next ]]; then
  echo "ERROR: next binary still missing after install" >&2
  exit 1
fi

echo "==> Starting frontend on :3000"
NEXT_PUBLIC_DEMO_MODE=true npm run dev &
WEB_PID=$!

trap 'kill $API_PID $WEB_PID 2>/dev/null || true' EXIT
echo "API PID=$API_PID WEB PID=$WEB_PID"
echo "Open http://localhost:3000  · API docs http://localhost:8000/docs"
wait
