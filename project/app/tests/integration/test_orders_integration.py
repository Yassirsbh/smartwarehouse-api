from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import create
from app.models.order import OrderStatusEnum
from app.models.warehouse import Category, Item, Supplier


async def _setup_item(session: AsyncSession, qty: int = 50) -> Item:
    cat = await create(session, Category, {"name": "Test Category"})
    sup = await create(session, Supplier, {"name": "Test Supplier"})
    item = await create(session, Item, {
        "sku": f"TEST-{uuid.uuid4().hex[:6]}",
        "name": "Test Item",
        "unit_price": Decimal("100.00"),
        "quantity_on_hand": qty,
        "reorder_point": 5,
        "category_id": cat.id,
        "supplier_id": sup.id,
    })
    return item


@pytest.mark.integration
class TestOrderCRUD:
    async def test_create_order(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        resp = await client.post(
            "/orders/",
            json={
                "order_type": "SALE",
                "customer_name": "ACME Corp",
                "items": [{"item_id": item.id, "quantity": 3}],
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "PENDING"
        assert data["total_amount"] == "300.00"
        assert len(data["items"]) == 1

    async def test_get_order(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        create_resp = await client.post(
            "/orders/",
            json={"order_type": "PURCHASE", "items": [{"item_id": item.id, "quantity": 1}]},
            headers=auth_headers,
        )
        order_id = create_resp.json()["id"]
        resp = await client.get(f"/orders/{order_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == order_id

    async def test_get_nonexistent_order(self, client: AsyncClient, auth_headers: dict):
        fake_id = str(uuid.uuid4())
        resp = await client.get(f"/orders/{fake_id}", headers=auth_headers)
        assert resp.status_code == 404

    async def test_list_orders(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 1}]},
            headers=auth_headers,
        )
        resp = await client.get("/orders/", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    async def test_filter_orders_by_status(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 1}]},
            headers=auth_headers,
        )
        resp = await client.get("/orders/?status_filter=PENDING", headers=auth_headers)
        assert resp.status_code == 200
        for order in resp.json():
            assert order["status"] == "PENDING"

    async def test_update_order_notes(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        create_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 1}]},
            headers=auth_headers,
        )
        order_id = create_resp.json()["id"]
        resp = await client.patch(
            f"/orders/{order_id}",
            json={"notes": "Updated notes"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["notes"] == "Updated notes"


@pytest.mark.integration
class TestOrderStateTransitions:
    async def test_confirm_order(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 1}]},
            headers=auth_headers,
        )
        order_id = order_resp.json()["id"]
        resp = await client.post(f"/orders/{order_id}/confirm", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "CONFIRMED"

    async def test_full_happy_path(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session, qty=100)
        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 5}]},
            headers=auth_headers,
        )
        order_id = order_resp.json()["id"]

        await client.post(f"/orders/{order_id}/confirm", headers=auth_headers)
        await client.post(f"/orders/{order_id}/process", headers=auth_headers)
        await client.post(f"/orders/{order_id}/ship", headers=auth_headers)
        deliver_resp = await client.post(f"/orders/{order_id}/deliver", headers=auth_headers)

        assert deliver_resp.status_code == 200
        assert deliver_resp.json()["status"] == "DELIVERED"

    async def test_invalid_transition_returns_409(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 1}]},
            headers=auth_headers,
        )
        order_id = order_resp.json()["id"]
        resp = await client.post(f"/orders/{order_id}/ship", headers=auth_headers)
        assert resp.status_code == 409

    async def test_cancel_from_confirmed(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session)
        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 1}]},
            headers=auth_headers,
        )
        order_id = order_resp.json()["id"]
        await client.post(f"/orders/{order_id}/confirm", headers=auth_headers)
        resp = await client.post(f"/orders/{order_id}/cancel", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"

    async def test_ship_decrements_stock(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session, qty=20)
        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 5}]},
            headers=auth_headers,
        )
        order_id = order_resp.json()["id"]
        await client.post(f"/orders/{order_id}/confirm", headers=auth_headers)
        await client.post(f"/orders/{order_id}/process", headers=auth_headers)
        await client.post(f"/orders/{order_id}/ship", headers=auth_headers)

        item_resp = await client.get(f"/items/{item.id}", headers=auth_headers)
        assert item_resp.json()["quantity_on_hand"] == 15

    async def test_cancel_from_processing_does_not_restore_stock(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session, qty=30)
        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 10}]},
            headers=auth_headers,
        )
        order_id = order_resp.json()["id"]
        await client.post(f"/orders/{order_id}/confirm", headers=auth_headers)
        await client.post(f"/orders/{order_id}/process", headers=auth_headers)

        cancel_resp = await client.post(f"/orders/{order_id}/cancel", headers=auth_headers)
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "CANCELLED"

        item_resp = await client.get(f"/items/{item.id}", headers=auth_headers)
        assert item_resp.json()["quantity_on_hand"] == 30

    async def test_cancel_from_shipped_restores_stock(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        item = await _setup_item(session, qty=50)
        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item.id, "quantity": 10}]},
            headers=auth_headers,
        )
        order_id = order_resp.json()["id"]
        await client.post(f"/orders/{order_id}/confirm", headers=auth_headers)
        await client.post(f"/orders/{order_id}/process", headers=auth_headers)
        await client.post(f"/orders/{order_id}/ship", headers=auth_headers)

        cancel_resp = await client.post(f"/orders/{order_id}/cancel", headers=auth_headers)
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "CANCELLED"

        item_resp = await client.get(f"/items/{item.id}", headers=auth_headers)
        assert item_resp.json()["quantity_on_hand"] == 50
