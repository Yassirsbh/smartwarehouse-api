from __future__ import annotations

from decimal import Decimal

import pytest
from sqlmodel.ext.asyncio.session import AsyncSession

from app.crud import create
from app.models.warehouse import Item
from app.services.stock_service import get_items_below_threshold, get_stock_levels


async def _make_item(session: AsyncSession, sku: str, qty: int, reorder: int = 10) -> Item:
    return await create(session, Item, {
        "sku": sku,
        "name": f"Item {sku}",
        "unit_price": Decimal("10.00"),
        "quantity_on_hand": qty,
        "reorder_point": reorder,
    })


@pytest.mark.unit
class TestGetStockLevels:
    async def test_returns_all_active_items(self, session: AsyncSession):
        await _make_item(session, "A001", 100)
        await _make_item(session, "A002", 5)
        levels = await get_stock_levels(session)
        assert len(levels) == 2

    async def test_low_stock_flag_set_correctly(self, session: AsyncSession):
        await _make_item(session, "B001", 5, reorder=10)
        await _make_item(session, "B002", 20, reorder=10)
        levels = await get_stock_levels(session)
        skus_low = {sl.sku for sl in levels if sl.is_low_stock}
        skus_ok = {sl.sku for sl in levels if not sl.is_low_stock}
        assert "B001" in skus_low
        assert "B002" in skus_ok

    async def test_item_at_exact_threshold_is_low_stock(self, session: AsyncSession):
        await _make_item(session, "C001", 10, reorder=10)
        levels = await get_stock_levels(session)
        assert levels[0].is_low_stock is True

    async def test_only_low_stock_filter(self, session: AsyncSession):
        await _make_item(session, "D001", 3, reorder=10)
        await _make_item(session, "D002", 50, reorder=10)
        levels = await get_stock_levels(session, only_low_stock=True)
        assert len(levels) == 1
        assert levels[0].sku == "D001"

    async def test_empty_warehouse_returns_empty(self, session: AsyncSession):
        levels = await get_stock_levels(session)
        assert levels == []

    async def test_stock_level_contains_correct_fields(self, session: AsyncSession):
        await _make_item(session, "E001", 15, reorder=5)
        levels = await get_stock_levels(session)
        sl = levels[0]
        assert sl.sku == "E001"
        assert sl.quantity_on_hand == 15
        assert sl.reorder_point == 5
        assert sl.unit_price == Decimal("10.00")
        assert sl.is_low_stock is False


@pytest.mark.unit
class TestGetItemsBelowThreshold:
    async def test_returns_items_below_threshold(self, session: AsyncSession):
        await _make_item(session, "F001", 2, reorder=10)
        await _make_item(session, "F002", 50, reorder=10)
        below = await get_items_below_threshold(session)
        assert len(below) == 1
        assert below[0].sku == "F001"

    async def test_returns_empty_when_none_below(self, session: AsyncSession):
        await _make_item(session, "G001", 100, reorder=5)
        below = await get_items_below_threshold(session)
        assert below == []

    async def test_inactive_items_excluded(self, session: AsyncSession):
        item = await _make_item(session, "H001", 2, reorder=10)
        item.is_active = False
        session.add(item)
        await session.commit()
        below = await get_items_below_threshold(session)
        assert below == []
