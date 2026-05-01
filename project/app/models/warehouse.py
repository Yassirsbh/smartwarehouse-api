from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, String
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.order import OrderItem


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MovementTypeEnum(str, Enum):
    INBOUND = "INBOUND"
    OUTBOUND = "OUTBOUND"
    ADJUSTMENT = "ADJUSTMENT"
    RETURN = "RETURN"


class Category(SQLModel, table=True):
    __tablename__ = "categories"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=_utcnow)

    items: List["Item"] = Relationship(back_populates="category")


class Supplier(SQLModel, table=True):
    __tablename__ = "suppliers"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True, max_length=200)
    contact_email: Optional[str] = Field(default=None, max_length=200)
    contact_phone: Optional[str] = Field(default=None, max_length=50)
    address: Optional[str] = Field(default=None, max_length=500)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=_utcnow)

    items: List["Item"] = Relationship(back_populates="supplier")


class Item(SQLModel, table=True):
    __tablename__ = "items"

    id: Optional[int] = Field(default=None, primary_key=True)
    sku: str = Field(unique=True, index=True, max_length=100)
    name: str = Field(index=True, max_length=300)
    description: Optional[str] = Field(default=None, max_length=1000)
    barcode: Optional[str] = Field(default=None, unique=True, index=True, max_length=100)
    unit_price: Decimal = Field(default=Decimal("0.00"), max_digits=10, decimal_places=2)
    quantity_on_hand: int = Field(default=0)
    reorder_point: int = Field(default=10)
    category_id: Optional[int] = Field(default=None, foreign_key="categories.id")
    supplier_id: Optional[int] = Field(default=None, foreign_key="suppliers.id")
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    category: Optional[Category] = Relationship(back_populates="items")
    supplier: Optional[Supplier] = Relationship(back_populates="items")
    stock_movements: List["StockMovement"] = Relationship(back_populates="item")
    order_items: List["OrderItem"] = Relationship(back_populates="item")


class StockMovement(SQLModel, table=True):
    __tablename__ = "stock_movements"

    id: Optional[int] = Field(default=None, primary_key=True)
    item_id: int = Field(foreign_key="items.id", index=True)
    movement_type: MovementTypeEnum = Field(sa_column=Column(String(20), nullable=False))
    quantity: int
    reference_id: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=_utcnow)

    item: Optional[Item] = Relationship(back_populates="stock_movements")
