from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.broadcast import ConnectionManager


@pytest.mark.unit
class TestConnectionManagerConnect:
    async def test_connect_accepts_websocket(self):
        manager = ConnectionManager()
        ws = AsyncMock()
        await manager.connect(ws)
        ws.accept.assert_awaited_once()

    async def test_connect_adds_to_active_connections(self):
        manager = ConnectionManager()
        ws = AsyncMock()
        await manager.connect(ws)
        assert manager.active_connections == 1

    async def test_connect_multiple_clients(self):
        manager = ConnectionManager()
        ws1, ws2, ws3 = AsyncMock(), AsyncMock(), AsyncMock()
        await manager.connect(ws1)
        await manager.connect(ws2)
        await manager.connect(ws3)
        assert manager.active_connections == 3


@pytest.mark.unit
class TestConnectionManagerDisconnect:
    async def test_disconnect_removes_client(self):
        manager = ConnectionManager()
        ws = AsyncMock()
        await manager.connect(ws)
        manager.disconnect(ws)
        assert manager.active_connections == 0

    async def test_disconnect_only_removes_target_client(self):
        manager = ConnectionManager()
        ws1, ws2 = AsyncMock(), AsyncMock()
        await manager.connect(ws1)
        await manager.connect(ws2)
        manager.disconnect(ws1)
        assert manager.active_connections == 1


@pytest.mark.unit
class TestConnectionManagerBroadcast:
    async def test_broadcast_sends_json_to_all_clients(self):
        manager = ConnectionManager()
        ws1, ws2 = AsyncMock(), AsyncMock()
        await manager.connect(ws1)
        await manager.connect(ws2)

        await manager.broadcast({"event": "test", "value": 42})

        expected = json.dumps({"event": "test", "value": 42})
        ws1.send_text.assert_awaited_once_with(expected)
        ws2.send_text.assert_awaited_once_with(expected)

    async def test_broadcast_no_clients_does_nothing(self):
        manager = ConnectionManager()
        await manager.broadcast({"event": "stock_alert"})

    async def test_broadcast_removes_dead_connections(self):
        manager = ConnectionManager()
        dead_ws = AsyncMock()
        dead_ws.send_text.side_effect = RuntimeError("connection closed")
        healthy_ws = AsyncMock()

        await manager.connect(dead_ws)
        await manager.connect(healthy_ws)

        await manager.broadcast({"event": "test"})

        assert manager.active_connections == 1
        healthy_ws.send_text.assert_awaited_once()

    async def test_broadcast_payload_is_valid_json(self):
        manager = ConnectionManager()
        ws = AsyncMock()
        await manager.connect(ws)

        payload = {"event": "barcode_scan", "item_id": 1, "sku": "ABC-001", "quantity": 5}
        await manager.broadcast(payload)

        call_args = ws.send_text.call_args[0][0]
        parsed = json.loads(call_args)
        assert parsed == payload
