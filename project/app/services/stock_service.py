from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.models.warehouse import Item


@dataclass
class StockLevel:
    item_id: int
    sku: str
    name: str
    quantity_on_hand: int
    reorder_point: int
    unit_price: Decimal
    is_low_stock: bool


async def get_stock_levels(session: AsyncSession, only_low_stock: bool = False) -> list[StockLevel]:
    stmt = select(Item).where(Item.is_active == True)
    if only_low_stock:
        stmt = stmt.where(Item.quantity_on_hand <= Item.reorder_point)
    result = await session.exec(stmt)
    items = result.all()

    return [
        StockLevel(
            item_id=item.id,
            sku=item.sku,
            name=item.name,
            quantity_on_hand=item.quantity_on_hand,
            reorder_point=item.reorder_point,
            unit_price=item.unit_price,
            is_low_stock=item.quantity_on_hand <= item.reorder_point,
        )
        for item in items
    ]


async def get_items_below_threshold(session: AsyncSession) -> list[Item]:
    stmt = select(Item).where(
        Item.is_active == True,
        Item.quantity_on_hand <= Item.reorder_point,
    )
    result = await session.exec(stmt)
    return list(result.all())
