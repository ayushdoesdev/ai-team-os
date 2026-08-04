#!/usr/bin/env bash
# One-command local stack for AI Team OS
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required. Install Docker Desktop / Engine, then re-run." >&2
  exit 1
fi

echo "Starting AI Team OS (db + redis + api + web)…"
docker compose up --build "$@"
