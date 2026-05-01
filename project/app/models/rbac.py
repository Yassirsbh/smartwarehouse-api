from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Permission(SQLModel, table=True):
    __tablename__ = "permissions"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True, max_length=100)
    description: Optional[str] = Field(default=None, max_length=300)
    created_at: datetime = Field(default_factory=_utcnow)


class Role(SQLModel, table=True):
    __tablename__ = "roles"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True, max_length=100)
    description: Optional[str] = Field(default=None, max_length=300)
    created_at: datetime = Field(default_factory=_utcnow)


class RolePermission(SQLModel, table=True):
    __tablename__ = "role_permissions"

    role_id: int = Field(foreign_key="roles.id", primary_key=True)
    permission_id: int = Field(foreign_key="permissions.id", primary_key=True)


class UserRole(SQLModel, table=True):
    __tablename__ = "user_roles"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_email: str = Field(index=True, max_length=200)
    role_id: int = Field(foreign_key="roles.id")
    created_at: datetime = Field(default_factory=_utcnow)


class UserPermission(SQLModel, table=True):
    """Permesso diretto su utente con override (granted=False nega il permesso)."""

    __tablename__ = "user_permissions"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_email: str = Field(index=True, max_length=200)
    permission_id: int = Field(foreign_key="permissions.id")
    granted: bool = Field(default=True)
    created_at: datetime = Field(default_factory=_utcnow)
