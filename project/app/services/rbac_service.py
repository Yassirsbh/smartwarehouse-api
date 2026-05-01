from __future__ import annotations

from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.models.rbac import Permission, Role, RolePermission, UserPermission, UserRole


class RBACService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_permission_by_name(self, name: str) -> Permission | None:
        result = await self.session.exec(select(Permission).where(Permission.name == name))
        return result.first()

    async def get_role_by_name(self, name: str) -> Role | None:
        result = await self.session.exec(select(Role).where(Role.name == name))
        return result.first()

    async def get_user_permissions(self, user_email: str) -> set[str]:
        user_roles_result = await self.session.exec(
            select(UserRole).where(UserRole.user_email == user_email)
        )
        user_roles = user_roles_result.all()

        role_permission_names: set[str] = set()
        for ur in user_roles:
            rp_result = await self.session.exec(
                select(RolePermission).where(RolePermission.role_id == ur.role_id)
            )
            for rp in rp_result.all():
                perm_result = await self.session.exec(
                    select(Permission).where(Permission.id == rp.permission_id)
                )
                perm = perm_result.first()
                if perm:
                    role_permission_names.add(perm.name)

        up_result = await self.session.exec(
            select(UserPermission).where(UserPermission.user_email == user_email)
        )
        user_perms = up_result.all()

        granted_overrides: set[str] = set()
        denied_overrides: set[str] = set()
        for up in user_perms:
            perm_result = await self.session.exec(
                select(Permission).where(Permission.id == up.permission_id)
            )
            perm = perm_result.first()
            if perm:
                if up.granted:
                    granted_overrides.add(perm.name)
                else:
                    denied_overrides.add(perm.name)

        effective = (role_permission_names | granted_overrides) - denied_overrides
        return effective

    async def has_permission(self, user_email: str, permission_name: str) -> bool:
        perms = await self.get_user_permissions(user_email)
        return permission_name in perms

    async def create_permission(self, name: str, description: str | None = None) -> Permission:
        perm = Permission(name=name, description=description)
        self.session.add(perm)
        await self.session.commit()
        await self.session.refresh(perm)
        return perm

    async def create_role(self, name: str, description: str | None = None) -> Role:
        role = Role(name=name, description=description)
        self.session.add(role)
        await self.session.commit()
        await self.session.refresh(role)
        return role

    async def assign_permission_to_role(self, role_name: str, permission_name: str) -> None:
        role = await self.get_role_by_name(role_name)
        perm = await self.get_permission_by_name(permission_name)
        if not role or not perm:
            raise ValueError(f"Role '{role_name}' or permission '{permission_name}' not found")
        rp = RolePermission(role_id=role.id, permission_id=perm.id)
        self.session.add(rp)
        await self.session.commit()

    async def assign_role_to_user(self, user_email: str, role_name: str) -> None:
        role = await self.get_role_by_name(role_name)
        if not role:
            raise ValueError(f"Role '{role_name}' not found")
        ur = UserRole(user_email=user_email, role_id=role.id)
        self.session.add(ur)
        await self.session.commit()

    async def remove_role_from_user(self, user_email: str, role_name: str) -> None:
        role = await self.get_role_by_name(role_name)
        if not role:
            raise ValueError(f"Role '{role_name}' not found")
        result = await self.session.exec(
            select(UserRole).where(
                UserRole.user_email == user_email,
                UserRole.role_id == role.id,
            )
        )
        ur = result.first()
        if ur:
            await self.session.delete(ur)
            await self.session.commit()

    async def assign_permission_to_user(
        self, user_email: str, permission_name: str, granted: bool = True
    ) -> None:
        perm = await self.get_permission_by_name(permission_name)
        if not perm:
            raise ValueError(f"Permission '{permission_name}' not found")
        up = UserPermission(user_email=user_email, permission_id=perm.id, granted=granted)
        self.session.add(up)
        await self.session.commit()
