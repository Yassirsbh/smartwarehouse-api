from __future__ import annotations

import asyncio
import json
import logging

import aiomqtt

from app.config import get_settings

logger = logging.getLogger(__name__)

_client: aiomqtt.Client | None = None
_client_task: asyncio.Task | None = None
_publish_queue: asyncio.Queue = asyncio.Queue()


async def _mqtt_loop(host: str, port: int) -> None:
    """Mantiene la connessione MQTT e processa la coda di publish."""
    global _client
    settings = get_settings()
    while True:
        try:
            async with aiomqtt.Client(
                hostname=host,
                port=port,
                username=settings.mqtt_username,
                password=settings.mqtt_password,
            ) as client:
                _client = client
                logger.info("MQTT connected to %s:%s", host, port)
                while True:
                    topic, payload = await _publish_queue.get()
                    try:
                        await client.publish(topic, payload=payload.encode(), qos=1)
                    except Exception as e:
                        logger.error("MQTT publish error: %s", e)
                    finally:
                        _publish_queue.task_done()
        except aiomqtt.MqttError as e:
            logger.warning("MQTT disconnected: %s — reconnecting in 5s", e)
            _client = None
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("MQTT loop cancelled")
            break


async def init_mqtt(host: str, port: int) -> asyncio.Task:
    global _client_task
    _client_task = asyncio.create_task(_mqtt_loop(host, port))
    return _client_task


async def stop_mqtt() -> None:
    global _client_task
    if _client_task and not _client_task.done():
        _client_task.cancel()
        try:
            await _client_task
        except asyncio.CancelledError:
            pass
    _client_task = None


async def publish_event(topic: str, payload: dict) -> None:
    """Aggiunge un evento alla coda di publish MQTT."""
    try:
        await _publish_queue.put((topic, json.dumps(payload)))
    except Exception as e:
        logger.error("Failed to enqueue MQTT event on topic '%s': %s", topic, e)
