from __future__ import annotations

import os
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

_main_engine = None
_legacy_engine = None
_main_session_factory = None
_legacy_session_factory = None


def _get_main_engine():
    global _main_engine, _main_session_factory
    if _main_engine is None:
        url = os.environ.get("DATABASE_URL", "")
        _main_engine = create_async_engine(url, echo=False)
        _main_session_factory = sessionmaker(
            _main_engine, class_=AsyncSession, expire_on_commit=False
        )
    return _main_engine, _main_session_factory


def _get_legacy_engine():
    global _legacy_engine, _legacy_session_factory
    if _legacy_engine is None:
        url = os.environ.get("LEGACY_DATABASE_URL", "")
        _legacy_engine = create_async_engine(url, echo=False)
        _legacy_session_factory = sessionmaker(
            _legacy_engine, class_=AsyncSession, expire_on_commit=False
        )
    return _legacy_engine, _legacy_session_factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    _, factory = _get_main_engine()
    async with factory() as session:
        yield session


async def get_legacy_session() -> AsyncGenerator[AsyncSession, None]:
    _, factory = _get_legacy_engine()
    async with factory() as session:
        yield session
