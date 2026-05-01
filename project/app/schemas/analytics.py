from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel


class StockLevelItem(BaseModel):
    item_id: int
    sku: str
    name: str
    quantity_on_hand: int
    reorder_point: int
    unit_price: Decimal
    is_low_stock: bool


class OrderStatsByStatus(BaseModel):
    status: str
    count: int


class DashboardResponse(BaseModel):
    total_items: int
    total_active_items: int
    total_suppliers: int
    total_categories: int
    total_orders: int
    orders_pending: int
    orders_confirmed: int
    orders_processing: int
    orders_shipped: int
    orders_delivered: int
    orders_cancelled: int
    total_stock_value: Decimal
    low_stock_items: int


class StockLevelsResponse(BaseModel):
    items: list[StockLevelItem]
    total: int
    low_stock_count: int


class OrderStatsResponse(BaseModel):
    by_status: list[OrderStatsByStatus]
    total: int
    period: str
