"""Security headers and HTTPS middleware."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        response.headers.setdefault(
            "X-XSS-Protection",
            "0",
        )
        if settings.is_production or settings.FORCE_HTTPS:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=63072000; includeSubDomains; preload",
            )
        # Do not set overly strict CSP on API JSON responses
        if "content-security-policy" not in {k.lower() for k in response.headers.keys()}:
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'none'; frame-ancestors 'none'",
            )
        return response


class HTTPSRedirectMiddleware:
    """Redirect HTTP → HTTPS when behind a proxy that sets X-Forwarded-Proto."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and (settings.FORCE_HTTPS or settings.is_production):
            headers = {
                k.decode("latin-1").lower(): v.decode("latin-1")
                for k, v in scope.get("headers", [])
            }
            proto = headers.get("x-forwarded-proto", "https")
            if proto == "http":
                host = headers.get("host", "localhost")
                path = scope.get("path", "/")
                query = scope.get("query_string", b"").decode("latin-1")
                url = f"https://{host}{path}"
                if query:
                    url = f"{url}?{query}"
                response = RedirectResponse(url=url, status_code=308)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
