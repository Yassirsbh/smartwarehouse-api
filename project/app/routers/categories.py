from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.crud import create, delete, read, read_all, update
from app.dependencies.database import get_session
from app.dependencies.rbac import requires_permission
from app.models.warehouse import Category
from app.schemas.warehouse import CategoryCreate, CategoryRead, CategoryUpdate

router = APIRouter()


@router.get("/", response_model=list[CategoryRead])
async def list_categories(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:read")),
):
    return await read_all(session, Category, offset=skip, limit=limit)


@router.get("/{category_id}", response_model=CategoryRead)
async def get_category(
    category_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:read")),
):
    return await read(session, Category, category_id)


@router.post("/", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category(
    body: CategoryCreate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:write")),
):
    try:
        return await create(session, Category, body.model_dump())
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category '{body.name}' already exists",
        )


@router.patch("/{category_id}", response_model=CategoryRead)
async def update_category(
    category_id: int,
    body: CategoryUpdate,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:write")),
):
    return await update(session, Category, category_id, body.model_dump(exclude_unset=True))


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(requires_permission("items:delete")),
):
    await delete(session, Category, category_id)
