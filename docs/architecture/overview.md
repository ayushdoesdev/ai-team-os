# Architecture

```text
┌─────────────┐     HTTPS      ┌────────────────┐
│  Next.js 15 │ ─────────────► │  FastAPI API   │
│  (Vercel)   │                │  (Railway)     │
└─────────────┘                └───────┬────────┘
                                       │
               ┌───────────────────────┼───────────────────────┐
               ▼                       ▼                       ▼
        ┌────────────┐         ┌──────────────┐        ┌─────────────┐
        │ PostgreSQL │         │ OpenAI       │        │ Supabase    │
        │ + pgvector │         │ Responses +  │        │ Auth/Storage│
        └────────────┘         │ Embeddings   │        └─────────────┘
                               └──────────────┘
```

## Backend layers

1. **API routes** — FastAPI routers, auth deps, OpenAPI
2. **Services** — business use-cases, orchestration
3. **Repositories** — SQLAlchemy data access
4. **Infrastructure** — DB, storage, GitHub, OpenAI
5. **Agents / RAG** — multi-agent runtime + retrieval

## AI orchestration

1. User message arrives on a conversation.
2. Optional RAG retrieval against project chunks (pgvector cosine).
3. Orchestrator selects agents (keyword + PM routing).
4. Agents respond sequentially with shared history.
5. Memories + citations persisted with messages.

## Auth

- Local JWT for development / email+password.
- Supabase JWT verification when `SUPABASE_JWT_SECRET` is set.
- Frontend can also use `@supabase/ssr` for OAuth providers.
