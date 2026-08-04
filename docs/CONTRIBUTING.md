# Contributing to AI Team OS

Thanks for helping improve AI Team OS.

## Development

1. Fork and clone the repository.
2. Copy `.env.example` to `.env`.
3. Start dependencies: `docker compose -f docker/docker-compose.yml up -d db redis`
4. Backend: `cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && alembic upgrade head && uvicorn app.main:app --reload`
5. Frontend: `cd frontend && npm install && npm run dev`

## Guidelines

- Prefer small, focused pull requests.
- Match existing architecture (repository + service layers on the backend).
- Add or update tests for behavioral changes.
- Run `pytest` and `npm run lint` before opening a PR.
- Do not commit secrets or real API keys.

## Commit style

Use conventional commits when possible:

- `feat:` new capability
- `fix:` bug fix
- `docs:` documentation only
- `test:` tests
- `chore:` tooling / deps

## Code of conduct

Be respectful. Harassment or discrimination is not tolerated.
