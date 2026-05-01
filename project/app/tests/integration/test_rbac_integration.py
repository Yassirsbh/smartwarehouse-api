from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.services.auth_service import create_access_token, hash_password


async def _create_user_with_role(
    session: AsyncSession,
    email: str,
    role_name: str,
    perm_names: list[str],
) -> str:
    user = User(email=email, full_name="Test", hashed_password=hash_password("pass"))
    session.add(user)
    await session.flush()

    role = Role(name=role_name)
    session.add(role)
    await session.flush()

    perms = []
    for pname in perm_names:
        p = Permission(name=pname)
        session.add(p)
        await session.flush()
        session.add(RolePermission(role_id=role.id, permission_id=p.id))
        perms.append(pname)

    session.add(UserRole(user_email=email, role_id=role.id))
    await session.commit()

    return create_access_token(subject=email, permissions=perms)


@pytest.mark.integration
class TestPermissionEnforcement:
    async def test_read_items_with_read_permission(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _create_user_with_role(
            session, "reader@test.com", "viewer_role", ["items:read"]
        )
        resp = await client.get("/items/", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    async def test_write_items_without_write_permission_denied(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _create_user_with_role(
            session, "readonly@test.com", "readonly_role", ["items:read"]
        )
        resp = await client.post(
            "/items/",
            json={"sku": "X001", "name": "Test"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 403

    async def test_no_token_returns_401(self, client: AsyncClient):
        resp = await client.get("/items/")
        assert resp.status_code == 401

    async def test_invalid_token_returns_401(self, client: AsyncClient):
        resp = await client.get("/items/", headers={"Authorization": "Bearer invalid.token.here"})
        assert resp.status_code == 401

    async def test_admin_can_list_roles(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _create_user_with_role(
            session, "admin@test.com", "admin_role", ["rbac:admin"]
        )
        resp = await client.get("/rbac/roles/", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_non_admin_cannot_list_roles(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _create_user_with_role(
            session, "user@test.com", "user_role", ["items:read"]
        )
        resp = await client.get("/rbac/roles/", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 403

    async def test_analytics_requires_analytics_read(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _create_user_with_role(
            session, "analyst@test.com", "analyst_role", ["analytics:read"]
        )
        resp = await client.get("/analytics/dashboard", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    async def test_analytics_denied_without_permission(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _create_user_with_role(
            session, "blocked@test.com", "blocked_role", ["items:read"]
        )
        resp = await client.get("/analytics/dashboard", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 403
