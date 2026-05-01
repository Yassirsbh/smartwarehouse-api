from __future__ import annotations

import json
import logging

logger = logging.getLogger(__name__)


async def handle_barcode_scan(payload: dict) -> None:
    logger.info(
        "Barcode scan: item_id=%s sku=%s qty=%s type=%s by=%s",
        payload.get("item_id"),
        payload.get("sku"),
        payload.get("quantity"),
        payload.get("type"),
        payload.get("by"),
    )


async def handle_stock_alert(payload: dict) -> None:
    logger.warning(
        "Stock alert: item_id=%s sku=%s qty=%s threshold=%s",
        payload.get("item_id"),
        payload.get("sku"),
        payload.get("quantity_on_hand"),
        payload.get("reorder_point"),
    )


async def handle_order_status(payload: dict) -> None:
    logger.info(
        "Order status change: order_id=%s status=%s by=%s",
        payload.get("order_id"),
        payload.get("new_status"),
        payload.get("by"),
    )


TOPIC_HANDLERS = {
    "warehouse/barcode/scan": handle_barcode_scan,
    "warehouse/stock/alert": handle_stock_alert,
    "warehouse/order/status": handle_order_status,
}


async def dispatch(topic: str, raw_payload: bytes) -> None:
    try:
        payload = json.loads(raw_payload.decode())
    except (json.JSONDecodeError, UnicodeDecodeError):
        logger.warning("Could not decode MQTT message on topic '%s'", topic)
        return

    handler = TOPIC_HANDLERS.get(topic)
    if handler:
        try:
            await handler(payload)
        except Exception as e:
            logger.error("Error in MQTT handler for '%s': %s", topic, e)
    else:
        logger.debug("No handler for MQTT topic '%s'", topic)
