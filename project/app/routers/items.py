from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.crud import create, delete, read, read_all, update
from app.dependencies.database import get_session
from app.dependencies.rbac import requires_permission
from app.models.warehouse import Item, MovementTypeEnum, StockMovement
from app.broadcast import manager as ws_manager
from app.mqtt import publish_event
from app.mqtt.topics import BARCODE_SCAN
from app.schemas.warehouse import BarcodeScanRequest, ItemCreate, ItemRead, ItemUpdate

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=list[ItemRead])
async def list_items(
    skip: int = 0,
    limit: int = 100,
    category_id: int | None = None,
    supplier_id: int | None = None,
    low_stock: bool = False,
    active_only: bool = True,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:read")),
):
    stmt = select(Item)
    if active_only:
        stmt = stmt.where(Item.is_active == True)
    if category_id is not None:
        stmt = stmt.where(Item.category_id == category_id)
    if supplier_id is not None:
        stmt = stmt.where(Item.supplier_id == supplier_id)
    if low_stock:
        stmt = stmt.where(Item.quantity_on_hand <= Item.reorder_point)
    stmt = stmt.offset(skip).limit(limit)
    result = await session.exec(stmt)
    items = result.all()
    return [ItemRead.from_orm_with_flag(i) for i in items]


@router.get("/{item_id}", response_model=ItemRead)
async def get_item(
    item_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:read")),
):
    item = await read(session, Item, item_id)
    return ItemRead.from_orm_with_flag(item)


@router.post("/", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
async def create_item(
    body: ItemCreate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:write")),
):
    try:
        item = await create(session, Item, body.model_dump())
        return ItemRead.from_orm_with_flag(item)
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Item with SKU '{body.sku}' already exists",
        )


@router.patch("/{item_id}", response_model=ItemRead)
async def update_item(
    item_id: int,
    body: ItemUpdate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:write")),
):
    data = body.model_dump(exclude_unset=True)
    data["updated_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    item = await update(session, Item, item_id, data)
    return ItemRead.from_orm_with_flag(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:delete")),
):
    item = await read(session, Item, item_id)
    item.is_active = False
    session.add(item)
    await session.commit()


@router.post("/{item_id}/barcode-scan", response_model=ItemRead)
async def barcode_scan(
    item_id: int,
    body: BarcodeScanRequest,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(requires_permission("items:write")),
):
    item = await read(session, Item, item_id)

    try:
        movement_type = MovementTypeEnum(body.movement_type)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid movement_type: {body.movement_type}",
        )

    if movement_type in (MovementTypeEnum.INBOUND, MovementTypeEnum.RETURN):
        item.quantity_on_hand += body.quantity
        delta = body.quantity
    else:
        delta = -body.quantity
        item.quantity_on_hand = max(0, item.quantity_on_hand + delta)

    item.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    movement = StockMovement(
        item_id=item.id,
        movement_type=movement_type,
        quantity=delta,
        notes=body.notes,
    )
    session.add(item)
    session.add(movement)
    await session.commit()
    await session.refresh(item)

    payload = {
        "event": "barcode_scan",
        "item_id": item_id,
        "sku": item.sku,
        "quantity": body.quantity,
        "type": body.movement_type,
        "by": user,
    }
    asyncio.create_task(publish_event(BARCODE_SCAN, payload))
    asyncio.create_task(ws_manager.broadcast(payload))

    return ItemRead.from_orm_with_flag(item)
