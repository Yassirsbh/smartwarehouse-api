import uuid
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, String
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.warehouse import Item


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class OrderStatusEnum(str, Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    PROCESSING = "PROCESSING"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class OrderTypeEnum(str, Enum):
    PURCHASE = "PURCHASE"
    SALE = "SALE"


class Order(SQLModel, table=True):
    __tablename__ = "orders"

    id: Optional[uuid.UUID] = Field(default_factory=uuid.uuid4, primary_key=True)
    order_number: str = Field(unique=True, index=True, max_length=50)
    order_type: OrderTypeEnum = Field(sa_column=Column(String(20), nullable=False))
    status: OrderStatusEnum = Field(
        default=OrderStatusEnum.PENDING,
        sa_column=Column(String(20), server_default="PENDING", nullable=False),
    )
    customer_name: Optional[str] = Field(default=None, max_length=200)
    supplier_id: Optional[int] = Field(default=None, foreign_key="suppliers.id")
    total_amount: Decimal = Field(default=Decimal("0.00"), max_digits=12, decimal_places=2)
    notes: Optional[str] = Field(default=None, max_length=1000)
    created_by: str = Field(index=True, max_length=200)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    items: List["OrderItem"] = Relationship(
        back_populates="order",
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: uuid.UUID = Field(foreign_key="orders.id", index=True)
    item_id: int = Field(foreign_key="items.id")
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(max_digits=10, decimal_places=2)

    order: Optional[Order] = Relationship(back_populates="items")
    item: Optional["Item"] = Relationship(back_populates="order_items")
