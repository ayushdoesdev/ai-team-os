"""GitHub OAuth and repository documentation import."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)

GITHUB_API = "https://api.github.com"
GITHUB_AUTHORIZE = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN = "https://github.com/login/oauth/access_token"


class GitHubService:
    def __init__(self) -> None:
        self.client_id = settings.GITHUB_CLIENT_ID
        self.client_secret = settings.GITHUB_CLIENT_SECRET

    @property
    def is_configured(self) -> bool:
        return bool(self.client_id and self.client_secret)

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "scope": "read:user repo",
            "state": state,
        }
        return f"{GITHUB_AUTHORIZE}?{urlencode(params)}"

    async def exchange_code(self, code: str, redirect_uri: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            token_resp = await client.post(
                GITHUB_TOKEN,
                headers={"Accept": "application/json"},
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": redirect_uri,
                },
            )
            token_resp.raise_for_status()
            token_data = token_resp.json()
            access_token = token_data.get("access_token")
            if not access_token:
                raise RuntimeError(f"GitHub token exchange failed: {token_data}")

            user_resp = await client.get(
                f"{GITHUB_API}/user",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                },
            )
            user_resp.raise_for_status()
            user = user_resp.json()
            return {
                "access_token": access_token,
                "scopes": (token_data.get("scope") or "").split(","),
                "github_user_id": str(user["id"]),
                "username": user["login"],
                "avatar_url": user.get("avatar_url"),
            }

    async def list_repos(self, access_token: str) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{GITHUB_API}/user/repos",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                },
                params={"per_page": 100, "sort": "updated"},
            )
            response.raise_for_status()
            repos = response.json()
            return [
                {
                    "full_name": r["full_name"],
                    "private": r["private"],
                    "default_branch": r.get("default_branch", "main"),
                    "description": r.get("description"),
                    "html_url": r.get("html_url"),
                }
                for r in repos
            ]

    async def fetch_docs(
        self,
        access_token: str,
        owner: str,
        repo: str,
        *,
        path: str = "",
        branch: str = "main",
    ) -> list[dict[str, str]]:
        """Fetch markdown/text documentation files from a repository path."""
        docs: list[dict[str, str]] = []
        await self._walk(access_token, owner, repo, path or "", branch, docs)
        return docs

    async def _walk(
        self,
        access_token: str,
        owner: str,
        repo: str,
        path: str,
        branch: str,
        docs: list[dict[str, str]],
        depth: int = 0,
    ) -> None:
        if depth > 4 or len(docs) >= 40:
            return
        url = f"{GITHUB_API}/repos/{owner}/{repo}/contents/{path}"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                url,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                },
                params={"ref": branch},
            )
            if response.status_code == 404:
                return
            response.raise_for_status()
            payload = response.json()

        items = payload if isinstance(payload, list) else [payload]
        for item in items:
            name = item.get("name", "")
            item_type = item.get("type")
            item_path = item.get("path", "")
            lower = name.lower()
            if item_type == "dir":
                if lower in {"docs", "documentation", ".github"} or depth == 0:
                    await self._walk(
                        access_token, owner, repo, item_path, branch, docs, depth + 1
                    )
            elif item_type == "file" and lower.endswith(
                (".md", ".mdx", ".txt", ".rst")
            ):
                content = await self._download_file(access_token, item.get("download_url"))
                if content:
                    docs.append({"path": item_path, "content": content, "filename": name})

    async def _download_file(self, access_token: str, download_url: str | None) -> str:
        if not download_url:
            return ""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                download_url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            return response.text
