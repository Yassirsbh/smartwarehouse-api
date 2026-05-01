from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.dependencies.database import get_legacy_session
from app.dependencies.rbac import requires_permission
from app.models.legacy import LegacyInventoryItem
from app.schemas.legacy import LegacyItemResponse

router = APIRouter()


@router.get("/legacy/", response_model=list[LegacyItemResponse])
async def list_legacy_inventory(
    skip: int = 0,
    limit: int = 100,
    location: str | None = None,
    legacy_sku: str | None = None,
    session: AsyncSession = Depends(get_legacy_session),
    _: str = Depends(requires_permission("items:read")),
):
    stmt = select(LegacyInventoryItem)
    if location:
        stmt = stmt.where(LegacyInventoryItem.warehouse_location == location)
    if legacy_sku:
        stmt = stmt.where(LegacyInventoryItem.legacy_sku == legacy_sku)
    stmt = stmt.offset(skip).limit(limit)
    result = await session.exec(stmt)
    return result.all()


@router.get("/legacy/{legacy_sku}", response_model=LegacyItemResponse)
async def get_legacy_item(
    legacy_sku: str,
    session: AsyncSession = Depends(get_legacy_session),
    _: str = Depends(requires_permission("items:read")),
):
    result = await session.exec(
        select(LegacyInventoryItem).where(LegacyInventoryItem.legacy_sku == legacy_sku)
    )
    item = result.first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Legacy item '{legacy_sku}' not found",
        )
    return item
