from __future__ import annotations

from pydantic import BaseModel


class RoleCreate(BaseModel):
    name: str
    description: str | None = None


class RoleRead(BaseModel):
    id: int
    name: str
    description: str | None = None

    model_config = {"from_attributes": True}


class PermissionCreate(BaseModel):
    name: str
    description: str | None = None


class PermissionRead(BaseModel):
    id: int
    name: str
    description: str | None = None

    model_config = {"from_attributes": True}
