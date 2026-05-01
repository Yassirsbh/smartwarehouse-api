from __future__ import annotations

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession

from app.crud import create, delete, read, read_all, update
from app.models.warehouse import Category


@pytest.mark.unit
class TestCRUDCreate:
    async def test_create_returns_object_with_id(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "Robotics", "description": "Robot parts"})
        assert cat.id is not None
        assert cat.name == "Robotics"

    async def test_create_persists_to_db(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "Sensors"})
        fetched = await session.get(Category, cat.id)
        assert fetched is not None
        assert fetched.name == "Sensors"

    async def test_create_with_minimal_fields(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "Misc"})
        assert cat.name == "Misc"
        assert cat.description is None


@pytest.mark.unit
class TestCRUDRead:
    async def test_read_existing_record(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "Microcontrollers"})
        fetched = await read(session, Category, cat.id)
        assert fetched.id == cat.id
        assert fetched.name == "Microcontrollers"

    async def test_read_nonexistent_raises_404(self, session: AsyncSession):
        with pytest.raises(HTTPException) as exc_info:
            await read(session, Category, 99999)
        assert exc_info.value.status_code == 404

    async def test_read_error_message_contains_model_name(self, session: AsyncSession):
        with pytest.raises(HTTPException) as exc_info:
            await read(session, Category, 99999)
        assert "Category" in exc_info.value.detail


@pytest.mark.unit
class TestCRUDReadAll:
    async def test_read_all_empty(self, session: AsyncSession):
        result = await read_all(session, Category)
        assert result == []

    async def test_read_all_returns_all(self, session: AsyncSession):
        await create(session, Category, {"name": "Cat A"})
        await create(session, Category, {"name": "Cat B"})
        await create(session, Category, {"name": "Cat C"})
        result = await read_all(session, Category)
        assert len(result) == 3

    async def test_read_all_with_filter(self, session: AsyncSession):
        await create(session, Category, {"name": "Active Cat"})
        await create(session, Category, {"name": "Other Cat"})
        result = await read_all(session, Category, filters={"name": "Active Cat"})
        assert len(result) == 1
        assert result[0].name == "Active Cat"

    async def test_read_all_limit(self, session: AsyncSession):
        for i in range(5):
            await create(session, Category, {"name": f"Cat {i}"})
        result = await read_all(session, Category, limit=3)
        assert len(result) == 3

    async def test_read_all_offset(self, session: AsyncSession):
        for i in range(5):
            await create(session, Category, {"name": f"Cat {i}"})
        result = await read_all(session, Category, limit=100, offset=3)
        assert len(result) == 2


@pytest.mark.unit
class TestCRUDUpdate:
    async def test_update_field(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "Old Name"})
        updated = await update(session, Category, cat.id, {"name": "New Name"})
        assert updated.name == "New Name"

    async def test_update_partial(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "Original", "description": "Desc"})
        updated = await update(session, Category, cat.id, {"description": "Updated Desc"})
        assert updated.name == "Original"
        assert updated.description == "Updated Desc"

    async def test_update_nonexistent_raises_404(self, session: AsyncSession):
        with pytest.raises(HTTPException) as exc_info:
            await update(session, Category, 99999, {"name": "ghost"})
        assert exc_info.value.status_code == 404


@pytest.mark.unit
class TestCRUDDelete:
    async def test_delete_removes_record(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "To Delete"})
        await delete(session, Category, cat.id)
        result = await session.get(Category, cat.id)
        assert result is None

    async def test_delete_then_read_raises_404(self, session: AsyncSession):
        cat = await create(session, Category, {"name": "Ephemeral"})
        await delete(session, Category, cat.id)
        with pytest.raises(HTTPException) as exc_info:
            await read(session, Category, cat.id)
        assert exc_info.value.status_code == 404

    async def test_delete_nonexistent_raises_404(self, session: AsyncSession):
        with pytest.raises(HTTPException) as exc_info:
            await delete(session, Category, 99999)
        assert exc_info.value.status_code == 404
