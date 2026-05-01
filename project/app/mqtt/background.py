from __future__ import annotations

import asyncio
import logging
import os

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from app.broadcast import manager as ws_manager
from app.mqtt.client import publish_event
from app.mqtt.topics import STOCK_ALERT
from app.services.stock_service import get_items_below_threshold

logger = logging.getLogger(__name__)

_CHECK_INTERVAL_SECONDS = 60


async def stock_alert_worker() -> None:
    logger.info("Stock alert worker started (interval=%ss)", _CHECK_INTERVAL_SECONDS)
    await asyncio.sleep(10)

    engine = create_async_engine(os.environ.get("DATABASE_URL", ""), echo=False)
    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    while True:
        try:
            async with session_factory() as session:
                items = await get_items_below_threshold(session)
                for item in items:
                    payload = {
                        "event": "stock_alert",
                        "item_id": item.id,
                        "sku": item.sku,
                        "name": item.name,
                        "quantity_on_hand": item.quantity_on_hand,
                        "reorder_point": item.reorder_point,
                    }
                    await publish_event(STOCK_ALERT, payload)
                    await ws_manager.broadcast(payload)

                if items:
                    logger.warning("Stock alert: %d items below reorder threshold", len(items))
        except asyncio.CancelledError:
            logger.info("Stock alert worker cancelled")
            await engine.dispose()
            break
        except Exception as e:
            logger.error("Error in stock_alert_worker: %s", e)
        await asyncio.sleep(_CHECK_INTERVAL_SECONDS)
