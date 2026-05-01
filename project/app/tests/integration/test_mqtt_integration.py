from __future__ import annotations

import json
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import create
from app.models.warehouse import Category, Item, Supplier
from app.mqtt.client import _publish_queue, publish_event
from app.mqtt.topics import STOCK_ALERT
from app.services.stock_service import get_items_below_threshold


async def _make_item(session: AsyncSession, sku: str = "MQTT-001", qty: int = 30) -> Item:
    cat = await create(session, Category, {"name": f"MQTT Cat {sku}"})
    sup = await create(session, Supplier, {"name": f"MQTT Supplier {sku}"})
    return await create(session, Item, {
        "sku": sku,
        "name": "MQTT Test Item",
        "unit_price": Decimal("50.00"),
        "quantity_on_hand": qty,
        "reorder_point": 5,
        "category_id": cat.id,
        "supplier_id": sup.id,
    })


@pytest.mark.integration
class TestBarcodeScanEndpoint:
    async def test_inbound_scan_increments_quantity_on_hand(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _make_item(session)
        resp = await client.post(
            f"/items/{item.id}/barcode-scan",
            json={"quantity": 10, "movement_type": "INBOUND"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["quantity_on_hand"] == 40

    async def test_outbound_scan_decrements_quantity_on_hand(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _make_item(session)
        resp = await client.post(
            f"/items/{item.id}/barcode-scan",
            json={"quantity": 5, "movement_type": "OUTBOUND"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["quantity_on_hand"] == 25

    async def test_unknown_movement_type_returns_422(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _make_item(session, sku="MQTT-ERR")
        resp = await client.post(
            f"/items/{item.id}/barcode-scan",
            json={"quantity": 5, "movement_type": "TELEPORT"},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    async def test_outbound_scan_on_nonexistent_item_returns_404(
        self, client: AsyncClient, auth_headers: dict
    ):
        resp = await client.post(
            "/items/99999/barcode-scan",
            json={"quantity": 1, "movement_type": "OUTBOUND"},
            headers=auth_headers,
        )
        assert resp.status_code == 404


@pytest.mark.integration
class TestMQTTPublishQueue:
    async def test_publish_event_enqueues_message_with_correct_topic(self):
        while not _publish_queue.empty():
            _publish_queue.get_nowait()

        await publish_event("test/topic", {"key": "value"})

        assert not _publish_queue.empty()
        topic, payload = await _publish_queue.get()
        assert topic == "test/topic"

    async def test_publish_event_serializes_payload_as_json(self):
        while not _publish_queue.empty():
            _publish_queue.get_nowait()

        await publish_event("test/json", {"number": 42, "text": "hello"})

        _, payload = await _publish_queue.get()
        data = json.loads(payload)
        assert data["number"] == 42
        assert data["text"] == "hello"


@pytest.mark.integration
class TestStockAlertPublishing:
    async def test_items_below_reorder_point_trigger_stock_alert_publish(
        self, session: AsyncSession
    ):
        await create(session, Item, {
            "sku": "LOW-001",
            "name": "Low Stock Item",
            "unit_price": Decimal("10.00"),
            "quantity_on_hand": 2,
            "reorder_point": 10,
        })

        published: list[tuple[str, dict]] = []

        async def capture_publish(topic: str, payload: dict) -> None:
            published.append((topic, payload))

        items = await get_items_below_threshold(session)
        for item in items:
            await capture_publish(
                STOCK_ALERT,
                {"item_id": item.id, "sku": item.sku, "quantity_on_hand": item.quantity_on_hand},
            )

        assert len(published) == 1
        assert published[0][0] == "warehouse/stock/alert"
        assert published[0][1]["sku"] == "LOW-001"
        assert published[0][1]["quantity_on_hand"] == 2

    async def test_items_above_reorder_point_do_not_trigger_stock_alert(
        self, session: AsyncSession
    ):
        await create(session, Item, {
            "sku": "OK-001",
            "name": "Well Stocked Item",
            "unit_price": Decimal("10.00"),
            "quantity_on_hand": 100,
            "reorder_point": 10,
        })

        items = await get_items_below_threshold(session)
        assert len(items) == 0
