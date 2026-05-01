from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class LegacyItemResponse(BaseModel):
    id: int
    legacy_sku: str
    product_name: str
    quantity: int
    warehouse_location: Optional[str] = None
    last_updated: Optional[str] = None
    notes: Optional[str] = None

    model_config = {"from_attributes": True}
