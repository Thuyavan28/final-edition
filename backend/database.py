from __future__ import annotations

from typing import AsyncGenerator
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.core.config import DATABASE_URL

_is_sqlite = DATABASE_URL.startswith("sqlite")

_engine_kwargs: dict = dict(
    pool_pre_ping=True,
    echo=False,
)

if _is_sqlite:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    import ssl
    from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

    _parsed = urlparse(DATABASE_URL)
    _qs = parse_qs(_parsed.query, keep_blank_values=True)
    _qs.pop("sslmode", None)
    DATABASE_URL = urlunparse(_parsed._replace(query=urlencode(_qs, doseq=True)))
    _engine_kwargs["pool_size"] = 10
    _engine_kwargs["max_overflow"] = 20
    if "neon.tech" in DATABASE_URL:
        _engine_kwargs["connect_args"] = {"ssl": ssl.create_default_context()}

engine = create_async_engine(DATABASE_URL, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
