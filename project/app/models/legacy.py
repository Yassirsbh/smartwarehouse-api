from __future__ import annotations

from typing import Optional

from sqlalchemy import MetaData
from sqlmodel import Field, SQLModel

legacy_metadata = MetaData()


class LegacyInventoryItem(SQLModel, table=True):
    """
    Rappresenta dati di inventario storici nel database MariaDB legacy.
    Usa un metadata separato per evitare conflitti con le migrazioni Alembic del DB principale.
    """

    __tablename__ = "legacy_inventory"
    metadata = legacy_metadata

    id: Optional[int] = Field(default=None, primary_key=True)
    legacy_sku: str = Field(index=True, max_length=50)
    product_name: str = Field(max_length=255)
    quantity: int = Field(default=0)
    warehouse_location: Optional[str] = Field(default=None, max_length=50)
    last_updated: Optional[str] = Field(default=None, max_length=50)
    notes: Optional[str] = None
