from __future__ import annotations

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None


class CategoryRead(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class SupplierCreate(BaseModel):
    name: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    is_active: bool = True


class SupplierRead(BaseModel):
    id: int
    name: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    is_active: bool

    model_config = {"from_attributes": True}


class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    is_active: Optional[bool] = None


class ItemCreate(BaseModel):
    sku: str
    name: str
    description: Optional[str] = None
    barcode: Optional[str] = None
    unit_price: Decimal = Decimal("0.00")
    quantity_on_hand: int = 0
    reorder_point: int = 10
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None


class ItemRead(BaseModel):
    id: int
    sku: str
    name: str
    description: Optional[str] = None
    barcode: Optional[str] = None
    unit_price: Decimal
    quantity_on_hand: int
    reorder_point: int
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    is_active: bool
    is_low_stock: bool = False

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_with_flag(cls, item) -> "ItemRead":
        data = cls.model_validate(item)
        data.is_low_stock = item.quantity_on_hand <= item.reorder_point
        return data


class ItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    barcode: Optional[str] = None
    unit_price: Optional[Decimal] = None
    quantity_on_hand: Optional[int] = None
    reorder_point: Optional[int] = None
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    is_active: Optional[bool] = None


class BarcodeScanRequest(BaseModel):
    quantity: int
    movement_type: str = "INBOUND"
    notes: Optional[str] = None
