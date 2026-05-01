from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel

from app.models.order import OrderStatusEnum, OrderTypeEnum


class OrderItemCreate(BaseModel):
    item_id: int
    quantity: int


class OrderItemRead(BaseModel):
    id: int
    item_id: int
    quantity: int
    unit_price: Decimal

    model_config = {"from_attributes": True}


class OrderCreate(BaseModel):
    order_type: OrderTypeEnum
    customer_name: Optional[str] = None
    supplier_id: Optional[int] = None
    notes: Optional[str] = None
    items: list[OrderItemCreate]


class OrderRead(BaseModel):
    id: uuid.UUID
    order_number: str
    order_type: OrderTypeEnum
    status: OrderStatusEnum
    customer_name: Optional[str] = None
    supplier_id: Optional[int] = None
    total_amount: Decimal
    notes: Optional[str] = None
    created_by: str
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead] = []

    model_config = {"from_attributes": True}


class OrderUpdate(BaseModel):
    customer_name: Optional[str] = None
    notes: Optional[str] = None
