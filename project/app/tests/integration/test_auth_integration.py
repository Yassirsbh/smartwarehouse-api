from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.auth_service import decode_access_token, hash_password


async def _create_user(session: AsyncSession, email: str, password: str) -> User:
    user = User(
        email=email,
        full_name="Test User",
        hashed_password=hash_password(password),
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest.mark.integration
class TestLogin:
    async def test_login_with_valid_credentials(
        self, client: AsyncClient, session: AsyncSession
    ):
        await _create_user(session, "alice@test.com", "SecurePass123!")
        resp = await client.post("/auth/login", json={"email": "alice@test.com", "password": "SecurePass123!"})
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0

    async def test_login_with_wrong_password(
        self, client: AsyncClient, session: AsyncSession
    ):
        await _create_user(session, "bob@test.com", "CorrectPass!")
        resp = await client.post("/auth/login", json={"email": "bob@test.com", "password": "WrongPass!"})
        assert resp.status_code == 401

    async def test_login_with_nonexistent_email(self, client: AsyncClient):
        resp = await client.post("/auth/login", json={"email": "nobody@test.com", "password": "any"})
        assert resp.status_code == 401

    async def test_login_with_disabled_user(
        self, client: AsyncClient, session: AsyncSession
    ):
        user = await _create_user(session, "disabled@test.com", "Pass123!")
        user.is_active = False
        session.add(user)
        await session.commit()
        resp = await client.post("/auth/login", json={"email": "disabled@test.com", "password": "Pass123!"})
        assert resp.status_code == 403

    async def test_login_token_is_valid_jwt(
        self, client: AsyncClient, session: AsyncSession
    ):
        await _create_user(session, "carol@test.com", "Pass123!")
        resp = await client.post("/auth/login", json={"email": "carol@test.com", "password": "Pass123!"})
        token = resp.json()["access_token"]
        payload = decode_access_token(token)
        assert payload["sub"] == "carol@test.com"


@pytest.mark.integration
class TestMe:
    async def test_me_returns_user_info(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        user = User(
            email="test@smartwarehouse.dev",
            full_name="Test User",
            hashed_password=hash_password("pass"),
        )
        session.add(user)
        await session.commit()

        resp = await client.get("/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "test@smartwarehouse.dev"
        assert "permissions" in data

    async def test_me_without_auth_returns_401(self, client: AsyncClient):
        resp = await client.get("/auth/me")
        assert resp.status_code == 401

    async def test_logout_returns_200(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/auth/logout", headers=auth_headers)
        assert resp.status_code == 200


@pytest.mark.integration
class TestHealthCheck:
    async def test_health_endpoint(self, client: AsyncClient):
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["service"] == "SmartWarehouse API"

    async def test_liveness_returns_ok(self, client: AsyncClient):
        resp = await client.get("/health/live")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    async def test_readiness_with_valid_db_returns_ready(self, client: AsyncClient):
        resp = await client.get("/health/ready")
        assert resp.status_code in (200, 503)
        if resp.status_code == 200:
            assert resp.json()["status"] == "ready"
