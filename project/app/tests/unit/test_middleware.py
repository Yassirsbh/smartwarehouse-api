from __future__ import annotations

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


def _build_app_with_middleware() -> FastAPI:
    from app.middleware.logging import RequestIDMiddleware

    app = FastAPI()
    app.add_middleware(RequestIDMiddleware)

    @app.get("/ping")
    async def ping():
        return {"pong": True}

    return app


@pytest.mark.unit
class TestRequestIDMiddleware:
    async def test_response_contains_x_request_id_header(self):
        app = _build_app_with_middleware()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/ping")
        assert "x-request-id" in resp.headers

    async def test_generated_request_id_is_uuid_format(self):
        import re
        app = _build_app_with_middleware()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/ping")
        rid = resp.headers["x-request-id"]
        assert re.match(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", rid
        )

    async def test_existing_request_id_is_propagated(self):
        app = _build_app_with_middleware()
        custom_id = "my-custom-request-id-123"
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/ping", headers={"X-Request-ID": custom_id})
        assert resp.headers["x-request-id"] == custom_id

    async def test_different_requests_get_different_ids(self):
        app = _build_app_with_middleware()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            r1 = await c.get("/ping")
            r2 = await c.get("/ping")
        assert r1.headers["x-request-id"] != r2.headers["x-request-id"]

    async def test_response_still_succeeds(self):
        app = _build_app_with_middleware()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/ping")
        assert resp.status_code == 200
        assert resp.json() == {"pong": True}
