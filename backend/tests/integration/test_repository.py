"""The repository against a real SQLite file in a temporary folder."""

from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.stations import STATIONS
from app.db.repository import WeatherRepository
from app.db.session import create_engine, create_tables
from app.processing.models import Station
from app.processing.months import Month
from tests.factories import reading, utc

JANUARY = Month(2024, 1)
FEBRUARY = Month(2024, 2)
FETCHED_AT = utc("2026-12-24T10:00:00Z")


async def _scalar(engine: AsyncEngine, sql: str) -> object:
    async with engine.connect() as connection:
        return (await connection.execute(text(sql))).scalar()


async def test_database_folder_is_created(tmp_path: Path, engine: AsyncEngine) -> None:
    assert (tmp_path / "data" / "weather.db").exists()


async def test_sqlite_enforces_foreign_keys_and_uses_wal(engine: AsyncEngine) -> None:
    assert await _scalar(engine, "PRAGMA foreign_keys") == 1
    assert await _scalar(engine, "PRAGMA journal_mode") == "wal"


async def test_an_in_memory_database_needs_no_folder() -> None:
    engine = create_engine("sqlite+aiosqlite:///:memory:")

    await create_tables(engine)

    assert await _scalar(engine, "PRAGMA foreign_keys") == 1
    await engine.dispose()


async def test_creating_tables_again_keeps_the_data(
    engine: AsyncEngine, repository: WeatherRepository
) -> None:
    await create_tables(engine)

    assert await _scalar(engine, "SELECT COUNT(*) FROM stations") == len(STATIONS)


async def test_readings_table_is_stored_in_key_order(engine: AsyncEngine) -> None:
    sql = await _scalar(engine, "SELECT sql FROM sqlite_master WHERE name = 'readings'")

    assert "WITHOUT ROWID" in str(sql)


async def test_readings_of_an_unknown_station_are_refused(repository: WeatherRepository) -> None:
    with pytest.raises(IntegrityError):
        await repository.save_month("99999", JANUARY, [reading("2024-01-15T00:00:00Z")], FETCHED_AT)


async def test_saving_stations_again_updates_them(
    engine: AsyncEngine, repository: WeatherRepository
) -> None:
    renamed = Station("89064", "Juan Carlos I", -62.66325, -60.38959, 12.0)

    await repository.save_stations([renamed])

    assert await _scalar(engine, "SELECT name FROM stations WHERE station_id = '89064'") == (
        "Juan Carlos I"
    )
    assert await _scalar(engine, "SELECT COUNT(*) FROM stations") == len(STATIONS)


async def test_readings_round_trip_with_missing_values_and_quality(
    repository: WeatherRepository,
) -> None:
    saved = [
        reading("2024-01-15T00:00:00Z", temperature=-1.4, pressure=987.2, wind_speed=6.1),
        reading("2024-01-15T00:10:00Z", temperature=None, quality_bad=True),
    ]

    await repository.save_month("89064", JANUARY, saved, FETCHED_AT)

    assert await repository.readings("89064", JANUARY.start, JANUARY.end) == saved


async def test_range_is_half_open_and_per_station(repository: WeatherRepository) -> None:
    times = ["2024-01-15T00:00:00Z", "2024-01-15T00:10:00Z", "2024-01-15T00:20:00Z"]
    await repository.save_month("89064", JANUARY, [reading(t) for t in times], FETCHED_AT)
    await repository.save_month("89070", JANUARY, [reading(times[0])], FETCHED_AT)

    found = await repository.readings("89064", utc(times[0]), utc(times[2]))

    assert [r.observed_at for r in found] == [utc(times[0]), utc(times[1])]


async def test_saving_a_month_again_updates_values_without_duplicates(
    engine: AsyncEngine, repository: WeatherRepository
) -> None:
    await repository.save_month(
        "89064", JANUARY, [reading("2024-01-15T00:00:00Z", temperature=1.0)], FETCHED_AT
    )
    later = utc("2026-12-24T11:00:00Z")

    await repository.save_month(
        "89064", JANUARY, [reading("2024-01-15T00:00:00Z", temperature=2.0)], later
    )

    [stored] = await repository.readings("89064", JANUARY.start, JANUARY.end)
    assert stored.temperature == 2.0
    assert await repository.fetched_at("89064", [JANUARY]) == {JANUARY: later}


async def test_an_empty_month_is_remembered_as_fetched(
    engine: AsyncEngine, repository: WeatherRepository
) -> None:
    await repository.save_month("89064", JANUARY, [], FETCHED_AT)

    assert await repository.fetched_at("89064", [JANUARY, FEBRUARY]) == {JANUARY: FETCHED_AT}
    assert await _scalar(engine, "SELECT records_received FROM fetched_months") == 0


async def test_fetched_months_are_per_station(repository: WeatherRepository) -> None:
    await repository.save_month("89070", JANUARY, [], FETCHED_AT)

    assert await repository.fetched_at("89064", [JANUARY]) == {}


async def test_all_fetched_months_of_a_station(repository: WeatherRepository) -> None:
    await repository.save_month("89064", JANUARY, [], FETCHED_AT)
    await repository.save_month("89064", FEBRUARY, [], FETCHED_AT)

    assert await repository.fetched_at("89064") == {JANUARY: FETCHED_AT, FEBRUARY: FETCHED_AT}


async def test_latest_reading_time(repository: WeatherRepository) -> None:
    assert await repository.latest_observed_at("89064") is None

    times = ["2024-01-15T00:10:00Z", "2024-01-15T00:00:00Z"]
    await repository.save_month("89064", JANUARY, [reading(t) for t in times], FETCHED_AT)

    assert await repository.latest_observed_at("89064") == utc("2024-01-15T00:10:00Z")
