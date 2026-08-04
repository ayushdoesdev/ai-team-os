"""Integration tests (require DATABASE_URL). Skipped when DB unavailable."""

import os

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

pytestmark = pytest.mark.asyncio


def db_available() -> bool:
    return bool(os.getenv("RUN_INTEGRATION_TESTS") == "1")


@pytest.mark.skipif(not db_available(), reason="Set RUN_INTEGRATION_TESTS=1 with Postgres")
async def test_signup_login_flow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        email = "integration@example.com"
        password = "password12345"
        signup = await client.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": password, "full_name": "Integration User"},
        )
        assert signup.status_code in (201, 400)
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        if signup.status_code == 201:
            assert login.status_code == 200
            assert "access_token" in login.json()
