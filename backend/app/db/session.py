"""Database engine setup."""

from pathlib import Path
from typing import Any

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.db.tables import Base


def create_engine(database_url: str) -> AsyncEngine:
    engine = create_async_engine(database_url)
    _prepare_sqlite(engine)
    return engine


async def create_tables(engine: AsyncEngine) -> None:
    """Create missing tables; existing tables and their data are left untouched."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


def _prepare_sqlite(engine: AsyncEngine) -> None:
    database = engine.url.database
    if database and database != ":memory:":
        # SQLite creates the file but not its folder; the default lives in `data/`.
        Path(database).parent.mkdir(parents=True, exist_ok=True)
    event.listen(engine.sync_engine, "connect", _configure_sqlite_connection)


def _configure_sqlite_connection(connection: Any, _record: object) -> None:
    cursor = connection.cursor()
    # SQLite ignores foreign keys unless asked, per connection.
    cursor.execute("PRAGMA foreign_keys = ON")
    # WAL lets requests read while the background refresh writes.
    cursor.execute("PRAGMA journal_mode = WAL")
    cursor.close()
