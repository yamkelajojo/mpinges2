from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings
from app.models.base import Base


def enable_sqlite_foreign_keys(dbapi_connection, _record) -> None:
    """Enforce foreign keys on SQLite (they are off by default).

    Registered by build_engine for SQLite URLs only: PRAGMA is SQLite syntax,
    and PostgreSQL/MySQL enforce foreign keys natively.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def build_engine(url: str | None = None) -> AsyncEngine:
    db_url = url or settings.async_database_url
    kwargs: dict = {"echo": False, "future": True}
    if db_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in db_url:
            from sqlalchemy.pool import StaticPool
            kwargs["poolclass"] = StaticPool
    else:
        kwargs["pool_pre_ping"] = True
        kwargs["poolclass"] = NullPool if settings.APP_ENV == "test" else None
        if kwargs["poolclass"] is None:
            del kwargs["poolclass"]
            kwargs["pool_size"] = 5
            kwargs["max_overflow"] = 10
    engine = create_async_engine(db_url, **kwargs)
    if db_url.startswith("sqlite"):
        from sqlalchemy import event

        event.listen(engine.sync_engine, "connect", enable_sqlite_foreign_keys)
    return engine


engine: AsyncEngine = build_engine()
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


__all__ = ["Base", "engine", "AsyncSessionLocal", "get_db", "build_engine"]
