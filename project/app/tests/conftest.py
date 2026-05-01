from __future__ import annotations

import os
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from app.crud import create
from app.dependencies.database import get_session
from app.main import app
from app.models.warehouse import Category, Item, Supplier
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://smartwh:smartwh_pass@web-db:5432/smartwarehouse_test")
os.environ.setdefault("LEGACY_DATABASE_URL", "mysql+aiomysql://legacy_user:legacy_pass@mariadb:3306/legacy_inventory")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-smartwarehouse-portfolio")
os.environ.setdefault("ENVIRONMENT", "test")

TEST_DB_URL = os.environ["DATABASE_URL"]
TEST_USER_EMAIL = "test@smartwarehouse.dev"

ALL_PERMISSIONS = [
    "items:read", "items:write", "items:delete",
    "orders:read", "orders:write", "orders:confirm",
    "orders:ship", "orders:deliver", "orders:cancel",
    "analytics:read",
    "suppliers:read", "suppliers:write",
    "rbac:admin",
]


def make_test_token(email: str = TEST_USER_EMAIL, permissions: list[str] | None = None) -> str:
    return create_access_token(
        subject=email,
        permissions=permissions if permissions is not None else ALL_PERMISSIONS,
    )


@pytest_asyncio.fixture(name="session")
async def session_fixture():
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
        await conn.run_sync(SQLModel.metadata.create_all)

    async with async_session() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(name="client")
async def client_fixture(session: AsyncSession):
    async def get_session_override():
        yield session

    app.dependency_overrides[get_session] = get_session_override
    try:
        with (
            patch("app.mqtt.client.publish_event", new=AsyncMock(return_value=None)),
            patch("app.broadcast.manager.broadcast", new=AsyncMock(return_value=None)),
        ):
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://testserver",
            ) as c:
                yield c
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(name="auth_headers")
def auth_headers_fixture() -> dict:
    return {"Authorization": f"Bearer {make_test_token()}"}


@pytest_asyncio.fixture(name="admin_user")
async def admin_user_fixture(session: AsyncSession) -> User:
    user = User(
        email="admin@smartwarehouse.dev",
        full_name="Test Admin",
        hashed_password=hash_password("Admin1234!"),
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture(name="sample_category")
async def sample_category_fixture(session: AsyncSession) -> Category:
    return await create(session, Category, {"name": "Electronics", "description": "Electronic components"})


@pytest_asyncio.fixture(name="sample_supplier")
async def sample_supplier_fixture(session: AsyncSession) -> Supplier:
    return await create(session, Supplier, {"name": "TechSupply Co.", "contact_email": "supply@tech.com"})


@pytest_asyncio.fixture(name="sample_item")
async def sample_item_fixture(session: AsyncSession, sample_category: Category, sample_supplier: Supplier) -> Item:
    return await create(session, Item, {
        "sku": "SKU-001",
        "name": "Arduino Uno R3",
        "unit_price": Decimal("25.00"),
        "quantity_on_hand": 50,
        "reorder_point": 10,
        "category_id": sample_category.id,
        "supplier_id": sample_supplier.id,
    })
