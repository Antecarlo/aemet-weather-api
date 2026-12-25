"""A real SQLite database in a temporary folder, seeded with the stations."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.stations import STATIONS
from app.db.repository import WeatherRepository
from app.db.session import create_engine, create_tables


@pytest.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    engine = create_engine(f"sqlite+aiosqlite:///{tmp_path / 'data' / 'weather.db'}")
    await create_tables(engine)
    yield engine
    await engine.dispose()


@pytest.fixture
async def repository(engine: AsyncEngine) -> WeatherRepository:
    repository = WeatherRepository(engine)
    await repository.save_stations(STATIONS.values())
    return repository
