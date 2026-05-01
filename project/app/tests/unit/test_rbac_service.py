from __future__ import annotations

import pytest
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.rbac import Permission, Role, RolePermission, UserPermission, UserRole
from app.services.rbac_service import RBACService


async def _seed_permission(session: AsyncSession, name: str) -> Permission:
    perm = Permission(name=name, description=f"Perm {name}")
    session.add(perm)
    await session.commit()
    await session.refresh(perm)
    return perm


async def _seed_role(session: AsyncSession, name: str) -> Role:
    role = Role(name=name, description=f"Role {name}")
    session.add(role)
    await session.commit()
    await session.refresh(role)
    return role


@pytest.mark.unit
class TestRBACServicePermissions:
    async def test_create_permission(self, session: AsyncSession):
        svc = RBACService(session)
        perm = await svc.create_permission("items:read", "Can read items")
        assert perm.id is not None
        assert perm.name == "items:read"

    async def test_get_permission_by_name(self, session: AsyncSession):
        await _seed_permission(session, "orders:write")
        svc = RBACService(session)
        perm = await svc.get_permission_by_name("orders:write")
        assert perm is not None
        assert perm.name == "orders:write"

    async def test_get_nonexistent_permission_returns_none(self, session: AsyncSession):
        svc = RBACService(session)
        perm = await svc.get_permission_by_name("nonexistent:perm")
        assert perm is None


@pytest.mark.unit
class TestRBACServiceRoles:
    async def test_create_role(self, session: AsyncSession):
        svc = RBACService(session)
        role = await svc.create_role("viewer", "Can only view")
        assert role.id is not None
        assert role.name == "viewer"

    async def test_get_role_by_name(self, session: AsyncSession):
        await _seed_role(session, "operator")
        svc = RBACService(session)
        role = await svc.get_role_by_name("operator")
        assert role is not None
        assert role.name == "operator"


@pytest.mark.unit
class TestRBACServiceUserPermissions:
    async def test_user_with_no_roles_has_no_permissions(self, session: AsyncSession):
        svc = RBACService(session)
        perms = await svc.get_user_permissions("nobody@test.com")
        assert perms == set()

    async def test_user_gets_permissions_from_role(self, session: AsyncSession):
        perm = await _seed_permission(session, "items:read")
        role = await _seed_role(session, "viewer")
        rp = RolePermission(role_id=role.id, permission_id=perm.id)
        session.add(rp)
        ur = UserRole(user_email="alice@test.com", role_id=role.id)
        session.add(ur)
        await session.commit()

        svc = RBACService(session)
        perms = await svc.get_user_permissions("alice@test.com")
        assert "items:read" in perms

    async def test_user_gets_union_of_multiple_roles(self, session: AsyncSession):
        p1 = await _seed_permission(session, "items:read")
        p2 = await _seed_permission(session, "orders:read")
        r1 = await _seed_role(session, "role1")
        r2 = await _seed_role(session, "role2")

        session.add(RolePermission(role_id=r1.id, permission_id=p1.id))
        session.add(RolePermission(role_id=r2.id, permission_id=p2.id))
        session.add(UserRole(user_email="bob@test.com", role_id=r1.id))
        session.add(UserRole(user_email="bob@test.com", role_id=r2.id))
        await session.commit()

        svc = RBACService(session)
        perms = await svc.get_user_permissions("bob@test.com")
        assert "items:read" in perms
        assert "orders:read" in perms

    async def test_denied_user_permission_overrides_role(self, session: AsyncSession):
        perm = await _seed_permission(session, "items:delete")
        role = await _seed_role(session, "manager")
        session.add(RolePermission(role_id=role.id, permission_id=perm.id))
        session.add(UserRole(user_email="carol@test.com", role_id=role.id))
        session.add(UserPermission(user_email="carol@test.com", permission_id=perm.id, granted=False))
        await session.commit()

        svc = RBACService(session)
        perms = await svc.get_user_permissions("carol@test.com")
        assert "items:delete" not in perms

    async def test_granted_user_permission_adds_to_permissions(self, session: AsyncSession):
        perm = await _seed_permission(session, "rbac:admin")
        session.add(UserPermission(user_email="dave@test.com", permission_id=perm.id, granted=True))
        await session.commit()

        svc = RBACService(session)
        perms = await svc.get_user_permissions("dave@test.com")
        assert "rbac:admin" in perms

    async def test_has_permission_true(self, session: AsyncSession):
        perm = await _seed_permission(session, "analytics:read")
        role = await _seed_role(session, "analyst")
        session.add(RolePermission(role_id=role.id, permission_id=perm.id))
        session.add(UserRole(user_email="eve@test.com", role_id=role.id))
        await session.commit()

        svc = RBACService(session)
        assert await svc.has_permission("eve@test.com", "analytics:read") is True

    async def test_has_permission_false(self, session: AsyncSession):
        svc = RBACService(session)
        assert await svc.has_permission("nobody@test.com", "rbac:admin") is False


@pytest.mark.unit
class TestRBACServiceAssignments:
    async def test_assign_role_to_user(self, session: AsyncSession):
        perm = await _seed_permission(session, "items:read")
        role = await _seed_role(session, "testrole")
        session.add(RolePermission(role_id=role.id, permission_id=perm.id))
        await session.commit()

        svc = RBACService(session)
        await svc.assign_role_to_user("frank@test.com", "testrole")
        perms = await svc.get_user_permissions("frank@test.com")
        assert "items:read" in perms

    async def test_remove_role_from_user(self, session: AsyncSession):
        perm = await _seed_permission(session, "orders:write")
        role = await _seed_role(session, "removerole")
        session.add(RolePermission(role_id=role.id, permission_id=perm.id))
        session.add(UserRole(user_email="grace@test.com", role_id=role.id))
        await session.commit()

        svc = RBACService(session)
        await svc.remove_role_from_user("grace@test.com", "removerole")
        perms = await svc.get_user_permissions("grace@test.com")
        assert "orders:write" not in perms

    async def test_assign_nonexistent_role_raises(self, session: AsyncSession):
        svc = RBACService(session)
        with pytest.raises(ValueError, match="not found"):
            await svc.assign_role_to_user("user@test.com", "nonexistent_role")
