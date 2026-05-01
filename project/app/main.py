from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.broadcast import manager as ws_manager  # noqa: F401 — ensures singleton is initialized
from app.config import get_settings
from app.middleware.logging import RequestIDMiddleware
from app.mqtt.background import stock_alert_worker
from app.mqtt.client import init_mqtt, stop_mqtt
from app.routers import analytics, auth, categories, inventory, items, orders, rbac_router, suppliers
from app.routers import ws as ws_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    mqtt_task = None
    alert_task = None

    try:
        mqtt_task = await init_mqtt(settings.mqtt_host, settings.mqtt_port)
        alert_task = asyncio.create_task(stock_alert_worker())
        logger.info("MQTT client and stock alert worker started")
    except Exception as e:
        logger.warning("Could not start MQTT services: %s", e)

    logger.info("SmartWarehouse API started (env=%s)", settings.environment)
    yield

    if alert_task and not alert_task.done():
        alert_task.cancel()
        try:
            await alert_task
        except asyncio.CancelledError:
            pass

    if mqtt_task and not mqtt_task.done():
        await stop_mqtt()

    logger.info("SmartWarehouse API shutdown complete")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="SmartWarehouse API",
        description=(
            "Intelligent warehouse management system with real-time MQTT monitoring, "
            "WebSocket live alerts, multi-database support, "
            "and granular RBAC authorization."
        ),
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(RequestIDMiddleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
    app.include_router(items.router, prefix="/items", tags=["Items"])
    app.include_router(categories.router, prefix="/categories", tags=["Categories"])
    app.include_router(suppliers.router, prefix="/suppliers", tags=["Suppliers"])
    app.include_router(orders.router, prefix="/orders", tags=["Orders"])
    app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
    app.include_router(inventory.router, prefix="/inventory", tags=["Legacy Inventory"])
    app.include_router(rbac_router.router, prefix="/rbac", tags=["RBAC"])
    app.include_router(ws_router.router, prefix="/ws", tags=["WebSocket"])

    @app.get("/health", tags=["Health"])
    async def health_check():
        return {
            "status": "healthy",
            "service": "SmartWarehouse API",
            "version": "1.0.0",
            "environment": settings.environment,
        }

    @app.get("/health/live", tags=["Health"])
    async def liveness():
        return {"status": "ok"}

    @app.get("/health/ready", tags=["Health"])
    async def readiness():
        try:
            engine = create_async_engine(os.environ.get("DATABASE_URL", ""), echo=False)
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            await engine.dispose()
            db_status = "ok"
        except Exception as e:
            logger.error("Readiness DB check failed: %s", e)
            db_status = "unavailable"

        if db_status != "ok":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"status": "not ready", "database": db_status},
            )
        return {"status": "ready", "database": db_status}

    return app


app = create_app()
