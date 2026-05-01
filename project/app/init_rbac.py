"""
Script di seed per inizializzare permessi, ruoli e utente admin.
Eseguito dall'entrypoint Docker dopo le migrazioni Alembic.
"""
from __future__ import annotations

import asyncio
import logging
import os

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.user import User
from app.services.auth_service import hash_password

logger = logging.getLogger(__name__)

ALL_PERMISSIONS = [
    ("items:read", "View items and categories"),
    ("items:write", "Create and update items"),
    ("items:delete", "Delete items"),
    ("orders:read", "View orders"),
    ("orders:write", "Create and update orders"),
    ("orders:confirm", "Confirm orders"),
    ("orders:ship", "Mark orders as shipped"),
    ("orders:deliver", "Mark orders as delivered"),
    ("orders:cancel", "Cancel orders"),
    ("analytics:read", "View analytics and dashboards"),
    ("suppliers:read", "View suppliers"),
    ("suppliers:write", "Create and update suppliers"),
    ("rbac:admin", "Manage roles and permissions"),
]

ROLES: dict[str, list[str]] = {
    "viewer": ["items:read", "orders:read", "analytics:read", "suppliers:read"],
    "operator": [
        "items:read", "items:write",
        "orders:read", "orders:write", "orders:confirm",
        "suppliers:read",
    ],
    "manager": [
        "items:read", "items:write",
        "orders:read", "orders:write", "orders:confirm",
        "orders:ship", "orders:deliver", "orders:cancel",
        "analytics:read",
        "suppliers:read", "suppliers:write",
    ],
    "admin": [perm for perm, _ in ALL_PERMISSIONS],
}


async def seed(session: AsyncSession) -> None:
    # Crea permessi
    perm_map: dict[str, Permission] = {}
    for name, description in ALL_PERMISSIONS:
        result = await session.exec(select(Permission).where(Permission.name == name))
        perm = result.first()
        if not perm:
            perm = Permission(name=name, description=description)
            session.add(perm)
            await session.flush()
            logger.info("Created permission: %s", name)
        perm_map[name] = perm

    await session.commit()

    # Crea ruoli e assegna permessi
    role_map: dict[str, Role] = {}
    for role_name, perm_names in ROLES.items():
        result = await session.exec(select(Role).where(Role.name == role_name))
        role = result.first()
        if not role:
            role = Role(name=role_name, description=f"{role_name.capitalize()} role")
            session.add(role)
            await session.flush()
            logger.info("Created role: %s", role_name)

            for pname in perm_names:
                perm = perm_map.get(pname)
                if perm:
                    rp = RolePermission(role_id=role.id, permission_id=perm.id)
                    session.add(rp)

        role_map[role_name] = role

    await session.commit()

    # Crea utente admin
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@smartwarehouse.dev")
    admin_password = os.environ.get("ADMIN_PASSWORD", "Admin1234!")

    result = await session.exec(select(User).where(User.email == admin_email))
    admin = result.first()
    if not admin:
        admin = User(
            email=admin_email,
            full_name="System Administrator",
            hashed_password=hash_password(admin_password),
        )
        session.add(admin)
        await session.flush()

        admin_role = role_map.get("admin")
        if admin_role:
            ur = UserRole(user_email=admin_email, role_id=admin_role.id)
            session.add(ur)

        await session.commit()
        logger.info("Created admin user: %s", admin_email)
    else:
        logger.info("Admin user already exists: %s", admin_email)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    db_url = os.environ.get("DATABASE_URL", "")
    engine = create_async_engine(db_url, echo=False)
    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        await seed(session)

    await engine.dispose()
    logger.info("RBAC seed completed successfully")


if __name__ == "__main__":
    asyncio.run(main())
