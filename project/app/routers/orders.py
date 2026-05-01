from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.dependencies.database import get_session
from app.dependencies.rbac import requires_permission
from app.models.order import Order, OrderStatusEnum
from app.mqtt import publish_event
from app.mqtt.topics import ORDER_CONFIRMED, ORDER_DELIVERED
from app.schemas.order import OrderCreate, OrderRead, OrderUpdate
from app.services.order_service import OrderService

router = APIRouter()


def _generate_order_number() -> str:
    now = datetime.now(timezone.utc)
    return f"ORD-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


@router.get("/", response_model=list[OrderRead])
async def list_orders(
    skip: int = 0,
    limit: int = 100,
    status_filter: OrderStatusEnum | None = None,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("orders:read")),
):
    stmt = select(Order)
    if status_filter:
        stmt = stmt.where(Order.status == status_filter)
    stmt = stmt.offset(skip).limit(limit).order_by(Order.created_at.desc())
    result = await session.exec(stmt)
    return result.all()


@router.get("/{order_id}", response_model=OrderRead)
async def get_order(
    order_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("orders:read")),
):
    order = await session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.post("/", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def create_order(
    body: OrderCreate,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(requires_permission("orders:write")),
):
    svc = OrderService(session)
    return await svc.create_order(
        order_number=_generate_order_number(),
        order_type=body.order_type,
        created_by=user,
        items_data=[i.model_dump() for i in body.items],
        customer_name=body.customer_name,
        supplier_id=body.supplier_id,
        notes=body.notes,
    )


@router.patch("/{order_id}", response_model=OrderRead)
async def update_order(
    order_id: uuid.UUID,
    body: OrderUpdate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("orders:write")),
):
    order = await session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(order, key, value)
    order.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    session.add(order)
    await session.commit()
    await session.refresh(order)
    return order


@router.post("/{order_id}/confirm", response_model=OrderRead)
async def confirm_order(
    order_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(requires_permission("orders:confirm")),
):
    svc = OrderService(session)
    order = await svc.transition_order(order_id, "confirm", user)
    asyncio.create_task(
        publish_event(ORDER_CONFIRMED, {"order_id": str(order_id), "by": user})
    )
    return order


@router.post("/{order_id}/process", response_model=OrderRead)
async def process_order(
    order_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(requires_permission("orders:write")),
):
    svc = OrderService(session)
    return await svc.transition_order(order_id, "process", user)


@router.post("/{order_id}/ship", response_model=OrderRead)
async def ship_order(
    order_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(requires_permission("orders:ship")),
):
    svc = OrderService(session)
    return await svc.transition_order(order_id, "ship", user)


@router.post("/{order_id}/deliver", response_model=OrderRead)
async def deliver_order(
    order_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(requires_permission("orders:deliver")),
):
    svc = OrderService(session)
    order = await svc.transition_order(order_id, "deliver", user)
    asyncio.create_task(
        publish_event(ORDER_DELIVERED, {"order_id": str(order_id), "by": user})
    )
    return order


@router.post("/{order_id}/cancel", response_model=OrderRead)
async def cancel_order(
    order_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: str = Depends(requires_permission("orders:cancel")),
):
    svc = OrderService(session)
    return await svc.transition_order(order_id, "cancel", user)
