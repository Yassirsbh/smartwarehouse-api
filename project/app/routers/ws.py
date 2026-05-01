from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.broadcast import manager

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/alerts")
async def websocket_alerts(websocket: WebSocket):
    """
    Real-time WebSocket feed.
    Emits stock alert events and barcode scan events as JSON messages.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Keep the connection alive; the server pushes data proactively.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
