from __future__ import annotations

from typing import Any, Type, TypeVar

from fastapi import HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import SQLModel, select

T = TypeVar("T", bound=SQLModel)


async def create(session: AsyncSession, model: Type[T], data: dict | SQLModel) -> T:
    if isinstance(data, SQLModel):
        data = data.model_dump(exclude_unset=True)
    obj = model(**data)
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


async def read(session: AsyncSession, model: Type[T], obj_id: Any) -> T:
    obj = await session.get(model, obj_id)
    if obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{model.__name__} with id '{obj_id}' not found",
        )
    return obj


async def read_all(
    session: AsyncSession,
    model: Type[T],
    filters: dict | None = None,
    order_by: Any = None,
    limit: int = 100,
    offset: int = 0,
) -> list[T]:
    stmt = select(model)
    if filters:
        for field, value in filters.items():
            stmt = stmt.where(getattr(model, field) == value)
    if order_by is not None:
        stmt = stmt.order_by(order_by)
    stmt = stmt.offset(offset).limit(limit)
    result = await session.exec(stmt)
    return list(result.all())


async def update(session: AsyncSession, model: Type[T], obj_id: Any, data: dict | SQLModel) -> T:
    obj = await read(session, model, obj_id)
    if isinstance(data, SQLModel):
        data = data.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(obj, key, value)
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


async def delete(session: AsyncSession, model: Type[T], obj_id: Any) -> None:
    obj = await read(session, model, obj_id)
    await session.delete(obj)
    await session.commit()
