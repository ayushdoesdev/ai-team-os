"""API v1 router aggregate."""

from fastapi import APIRouter

from app.api.v1.routes import (
    agents,
    analytics,
    auth,
    billing,
    chat,
    documents,
    github,
    notifications,
    projects,
    search,
    tasks,
    users,
    workspaces,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["Workspaces"])
api_router.include_router(projects.router, prefix="/projects", tags=["Projects"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
api_router.include_router(agents.router, prefix="/agents", tags=["AI Employees"])
api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
api_router.include_router(documents.router, prefix="/documents", tags=["Documents"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(search.router, prefix="/search", tags=["Search"])
api_router.include_router(billing.router, prefix="/billing", tags=["Billing"])
api_router.include_router(github.router, prefix="/github", tags=["GitHub"])
