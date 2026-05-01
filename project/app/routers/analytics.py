from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import func, select

from app.dependencies.database import get_session
from app.dependencies.rbac import requires_permission
from app.models.order import Order, OrderStatusEnum
from app.models.warehouse import Category, Item, Supplier
from app.schemas.analytics import (
    DashboardResponse,
    OrderStatsByStatus,
    OrderStatsResponse,
    StockLevelItem,
    StockLevelsResponse,
)
from app.services.stock_service import get_stock_levels

router = APIRouter()


@router.get("/dashboard", response_model=DashboardResponse)
async def dashboard(
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("analytics:read")),
):
    total_items = (await session.exec(select(func.count()).select_from(Item))).one()
    active_items = (
        await session.exec(select(func.count()).select_from(Item).where(Item.is_active == True))
    ).one()
    total_suppliers = (await session.exec(select(func.count()).select_from(Supplier))).one()
    total_categories = (await session.exec(select(func.count()).select_from(Category))).one()
    total_orders = (await session.exec(select(func.count()).select_from(Order))).one()

    order_counts: dict[str, int] = {}
    for s in OrderStatusEnum:
        count = (
            await session.exec(
                select(func.count()).select_from(Order).where(Order.status == s)
            )
        ).one()
        order_counts[s.value] = count

    low_stock = (
        await session.exec(
            select(func.count())
            .select_from(Item)
            .where(Item.is_active == True, Item.quantity_on_hand <= Item.reorder_point)
        )
    ).one()

    stock_value_result = await session.exec(
        select(func.sum(Item.unit_price * Item.quantity_on_hand)).where(Item.is_active == True)
    )
    stock_value = stock_value_result.one() or Decimal("0.00")

    return DashboardResponse(
        total_items=total_items,
        total_active_items=active_items,
        total_suppliers=total_suppliers,
        total_categories=total_categories,
        total_orders=total_orders,
        orders_pending=order_counts.get("PENDING", 0),
        orders_confirmed=order_counts.get("CONFIRMED", 0),
        orders_processing=order_counts.get("PROCESSING", 0),
        orders_shipped=order_counts.get("SHIPPED", 0),
        orders_delivered=order_counts.get("DELIVERED", 0),
        orders_cancelled=order_counts.get("CANCELLED", 0),
        total_stock_value=Decimal(str(stock_value)),
        low_stock_items=low_stock,
    )


@router.get("/stock-levels", response_model=StockLevelsResponse)
async def stock_levels(
    only_low_stock: bool = False,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("analytics:read")),
):
    levels = await get_stock_levels(session, only_low_stock=only_low_stock)
    items = [
        StockLevelItem(
            item_id=sl.item_id,
            sku=sl.sku,
            name=sl.name,
            quantity_on_hand=sl.quantity_on_hand,
            reorder_point=sl.reorder_point,
            unit_price=sl.unit_price,
            is_low_stock=sl.is_low_stock,
        )
        for sl in levels
    ]
    return StockLevelsResponse(
        items=items,
        total=len(items),
        low_stock_count=sum(1 for i in items if i.is_low_stock),
    )


@router.get("/order-stats", response_model=OrderStatsResponse)
async def order_stats(
    period: str = "month",
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("analytics:read")),
):
    by_status = []
    total = 0
    for s in OrderStatusEnum:
        count = (
            await session.exec(
                select(func.count()).select_from(Order).where(Order.status == s)
            )
        ).one()
        by_status.append(OrderStatsByStatus(status=s.value, count=count))
        total += count

    return OrderStatsResponse(by_status=by_status, total=total, period=period)
