from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from app.crud import create, delete, read, read_all, update
from app.dependencies.database import get_session
from app.dependencies.rbac import requires_permission
from app.models.warehouse import Supplier
from app.schemas.warehouse import SupplierCreate, SupplierRead, SupplierUpdate

router = APIRouter()


@router.get("/", response_model=list[SupplierRead])
async def list_suppliers(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("suppliers:read")),
):
    filters = {"is_active": True} if active_only else None
    return await read_all(session, Supplier, filters=filters, offset=skip, limit=limit)


@router.get("/{supplier_id}", response_model=SupplierRead)
async def get_supplier(
    supplier_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("suppliers:read")),
):
    return await read(session, Supplier, supplier_id)


@router.post("/", response_model=SupplierRead, status_code=status.HTTP_201_CREATED)
async def create_supplier(
    body: SupplierCreate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("suppliers:write")),
):
    try:
        return await create(session, Supplier, body.model_dump())
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Supplier '{body.name}' already exists",
        )


@router.patch("/{supplier_id}", response_model=SupplierRead)
async def update_supplier(
    supplier_id: int,
    body: SupplierUpdate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("suppliers:write")),
):
    return await update(session, Supplier, supplier_id, body.model_dump(exclude_unset=True))


@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_supplier(
    supplier_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("suppliers:write")),
):
    await delete(session, Supplier, supplier_id)
