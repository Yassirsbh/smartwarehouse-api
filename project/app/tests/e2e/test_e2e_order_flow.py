from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.auth_service import create_access_token, hash_password

_ALL_PERMISSIONS = [
    "items:read", "items:write", "items:delete",
    "orders:read", "orders:write", "orders:confirm",
    "orders:ship", "orders:deliver", "orders:cancel",
    "analytics:read",
    "suppliers:read", "suppliers:write",
    "rbac:admin",
]


async def _bootstrap_user(session: AsyncSession, email: str) -> str:
    user = User(
        email=email,
        full_name="E2E Test User",
        hashed_password=hash_password("E2EPass123!"),
    )
    session.add(user)
    await session.commit()
    return create_access_token(subject=email, permissions=_ALL_PERMISSIONS)


@pytest.mark.e2e
class TestCompleteOrderFlow:
    async def test_full_sale_order_lifecycle(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _bootstrap_user(session, "e2e@smartwarehouse.dev")
        headers = {"Authorization": f"Bearer {token}"}

        cat_resp = await client.post(
            "/categories/",
            json={"name": "Industrial Tools", "description": "Tools for industrial use"},
            headers=headers,
        )
        assert cat_resp.status_code == 201
        category_id = cat_resp.json()["id"]

        sup_resp = await client.post(
            "/suppliers/",
            json={"name": "Global Tools Inc.", "contact_email": "contact@globaltools.com"},
            headers=headers,
        )
        assert sup_resp.status_code == 201
        supplier_id = sup_resp.json()["id"]

        items = []
        for sku, name, price, qty in [
            ("DRILL-001", "Power Drill 18V", "89.99", 100),
            ("GRIND-001", "Angle Grinder 4.5in", "65.50", 50),
            ("WRENCH-SET", "Wrench Set 12pcs", "45.00", 200),
        ]:
            item_resp = await client.post(
                "/items/",
                json={
                    "sku": sku,
                    "name": name,
                    "unit_price": price,
                    "quantity_on_hand": qty,
                    "reorder_point": 10,
                    "category_id": category_id,
                    "supplier_id": supplier_id,
                },
                headers=headers,
            )
            assert item_resp.status_code == 201
            items.append(item_resp.json())

        list_resp = await client.get("/items/", headers=headers)
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == 3

        order_resp = await client.post(
            "/orders/",
            json={
                "order_type": "SALE",
                "customer_name": "Warehouse Solutions Ltd.",
                "items": [
                    {"item_id": items[0]["id"], "quantity": 10},
                    {"item_id": items[1]["id"], "quantity": 5},
                ],
                "notes": "E2E test order",
            },
            headers=headers,
        )
        assert order_resp.status_code == 201
        order = order_resp.json()
        order_id = order["id"]

        assert order["status"] == "PENDING"
        assert float(order["total_amount"]) == pytest.approx(
            10 * 89.99 + 5 * 65.50, abs=0.01
        )
        assert len(order["items"]) == 2

        get_resp = await client.get(f"/orders/{order_id}", headers=headers)
        assert get_resp.status_code == 200
        assert get_resp.json()["order_number"].startswith("ORD-")

        confirm_resp = await client.post(f"/orders/{order_id}/confirm", headers=headers)
        assert confirm_resp.status_code == 200
        assert confirm_resp.json()["status"] == "CONFIRMED"

        process_resp = await client.post(f"/orders/{order_id}/process", headers=headers)
        assert process_resp.status_code == 200
        assert process_resp.json()["status"] == "PROCESSING"

        ship_resp = await client.post(f"/orders/{order_id}/ship", headers=headers)
        assert ship_resp.status_code == 200
        assert ship_resp.json()["status"] == "SHIPPED"

        item1_resp = await client.get(f"/items/{items[0]['id']}", headers=headers)
        assert item1_resp.json()["quantity_on_hand"] == 90

        item2_resp = await client.get(f"/items/{items[1]['id']}", headers=headers)
        assert item2_resp.json()["quantity_on_hand"] == 45

        deliver_resp = await client.post(f"/orders/{order_id}/deliver", headers=headers)
        assert deliver_resp.status_code == 200
        assert deliver_resp.json()["status"] == "DELIVERED"

        cancel_resp = await client.post(f"/orders/{order_id}/cancel", headers=headers)
        assert cancel_resp.status_code == 409

        dash_resp = await client.get("/analytics/dashboard", headers=headers)
        assert dash_resp.status_code == 200
        dash = dash_resp.json()
        assert dash["total_items"] == 3
        assert dash["orders_delivered"] == 1
        assert dash["total_orders"] == 1

        stock_resp = await client.get("/analytics/stock-levels", headers=headers)
        assert stock_resp.status_code == 200
        stock = stock_resp.json()
        assert stock["total"] == 3
        assert stock["low_stock_count"] == 0

    async def test_order_cancel_from_confirmed_does_not_change_stock(
        self, client: AsyncClient, session: AsyncSession
    ):
        token = await _bootstrap_user(session, "cancel@smartwarehouse.dev")
        headers = {"Authorization": f"Bearer {token}"}

        cat_resp = await client.post("/categories/", json={"name": "Misc"}, headers=headers)
        category_id = cat_resp.json()["id"]

        item_resp = await client.post(
            "/items/",
            json={
                "sku": "CANCEL-001",
                "name": "Cancellable Item",
                "unit_price": "10.00",
                "quantity_on_hand": 20,
                "category_id": category_id,
            },
            headers=headers,
        )
        item_id = item_resp.json()["id"]

        order_resp = await client.post(
            "/orders/",
            json={"order_type": "SALE", "items": [{"item_id": item_id, "quantity": 3}]},
            headers=headers,
        )
        order_id = order_resp.json()["id"]
        await client.post(f"/orders/{order_id}/confirm", headers=headers)

        cancel_resp = await client.post(f"/orders/{order_id}/cancel", headers=headers)
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "CANCELLED"

        item_check = await client.get(f"/items/{item_id}", headers=headers)
        assert item_check.json()["quantity_on_hand"] == 20
