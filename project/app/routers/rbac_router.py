from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession

from app.crud import read_all
from app.dependencies.database import get_session
from app.dependencies.rbac import requires_permission
from app.models.rbac import Permission, Role
from app.schemas.rbac import PermissionCreate, PermissionRead, RoleCreate, RoleRead
from app.services.rbac_service import RBACService

router = APIRouter()


@router.get("/roles/", response_model=list[RoleRead])
async def list_roles(
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("rbac:admin")),
):
    return await read_all(session, Role)


@router.post("/roles/", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
async def create_role(
    body: RoleCreate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("rbac:admin")),
):
    rbac = RBACService(session)
    return await rbac.create_role(body.name, body.description)


@router.get("/permissions/", response_model=list[PermissionRead])
async def list_permissions(
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("rbac:admin")),
):
    return await read_all(session, Permission)


@router.post("/permissions/", response_model=PermissionRead, status_code=status.HTTP_201_CREATED)
async def create_permission(
    body: PermissionCreate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("rbac:admin")),
):
    rbac = RBACService(session)
    return await rbac.create_permission(body.name, body.description)


@router.post("/users/{email}/roles/{role_name}", status_code=status.HTTP_201_CREATED)
async def assign_role_to_user(
    email: str,
    role_name: str,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("rbac:admin")),
):
    rbac = RBACService(session)
    try:
        await rbac.assign_role_to_user(email, role_name)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return {"message": f"Role '{role_name}' assigned to '{email}'"}


@router.delete("/users/{email}/roles/{role_name}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_role_from_user(
    email: str,
    role_name: str,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("rbac:admin")),
):
    rbac = RBACService(session)
    try:
        await rbac.remove_role_from_user(email, role_name)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/users/{email}/permissions")
async def get_user_permissions(
    email: str,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("rbac:admin")),
):
    rbac = RBACService(session)
    perms = await rbac.get_user_permissions(email)
    return {"email": email, "permissions": sorted(perms)}
