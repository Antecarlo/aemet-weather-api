"""Reads and writes the stored data; the only module that knows about SQL."""

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime

from sqlalchemy import func, inspect, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.db.tables import Base, FetchedMonthRow, ReadingRow, StationRow
from app.processing.models import Reading, Station
from app.processing.months import Month


class WeatherRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def save_stations(self, stations: Iterable[Station]) -> None:
        """Insert the stations, or update them if they exist; safe to run on every startup."""
        rows = [
            {
                "station_id": s.station_id,
                "name": s.name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "altitude": s.altitude,
            }
            for s in stations
        ]
        async with self._sessions.begin() as session:
            await _upsert(session, StationRow, rows)

    async def save_month(
        self, station_id: str, month: Month, readings: Sequence[Reading], fetched_at: datetime
    ) -> None:
        """Store a month fetched from AEMET and record when it was fetched, atomically.

        Readings are upserted, so saving the same month again updates values in place.
        """
        fetch = {
            "station_id": station_id,
            "month": month.key,
            "fetched_at": _to_epoch(fetched_at),
            "records_received": len(readings),
        }
        async with self._sessions.begin() as session:
            await _upsert(session, ReadingRow, _reading_rows(station_id, readings))
            await _upsert(session, FetchedMonthRow, [fetch])

    async def fetched_at(
        self, station_id: str, months: Iterable[Month] | None = None
    ) -> dict[Month, datetime]:
        """When each of `months` (all of them if None) was last fetched; others are absent."""
        query = select(FetchedMonthRow.month, FetchedMonthRow.fetched_at).where(
            FetchedMonthRow.station_id == station_id
        )
        if months is not None:
            query = query.where(FetchedMonthRow.month.in_([m.key for m in months]))
        async with self._sessions() as session:
            rows = (await session.execute(query)).all()
        return {Month.from_key(key): _from_epoch(at) for key, at in rows}

    async def latest_observed_at(self, station_id: str) -> datetime | None:
        """Time of the newest stored reading, or None when nothing is stored."""
        query = select(func.max(ReadingRow.observed_at)).where(ReadingRow.station_id == station_id)
        async with self._sessions() as session:
            latest = await session.scalar(query)
        return None if latest is None else _from_epoch(latest)

    async def readings(self, station_id: str, start: datetime, end: datetime) -> list[Reading]:
        """Stored readings in the half-open range `[start, end)`, in time order."""
        query = (
            select(ReadingRow)
            .where(
                ReadingRow.station_id == station_id,
                ReadingRow.observed_at >= _to_epoch(start),
                ReadingRow.observed_at < _to_epoch(end),
            )
            .order_by(ReadingRow.observed_at)
        )
        async with self._sessions() as session:
            rows = (await session.scalars(query)).all()
        return [_to_reading(row) for row in rows]


async def _upsert(
    session: AsyncSession, model: type[Base], rows: Sequence[dict[str, object]]
) -> None:
    """Insert `rows`, updating the non-key columns of rows whose primary key already exists."""
    if not rows:
        return
    statement = insert(model)
    keys = [column.name for column in inspect(model).primary_key]
    updates = {name: statement.excluded[name] for name in rows[0] if name not in keys}
    await session.execute(statement.on_conflict_do_update(index_elements=keys, set_=updates), rows)


def _reading_rows(station_id: str, readings: Sequence[Reading]) -> list[dict[str, object]]:
    return [
        {
            "station_id": station_id,
            "observed_at": _to_epoch(r.observed_at),
            "temperature": r.temperature,
            "pressure": r.pressure,
            "wind_speed": r.wind_speed,
            "quality_bad": r.quality_bad,
        }
        for r in readings
    ]


def _to_reading(row: ReadingRow) -> Reading:
    return Reading(
        observed_at=_from_epoch(row.observed_at),
        temperature=row.temperature,
        pressure=row.pressure,
        wind_speed=row.wind_speed,
        quality_bad=row.quality_bad,
    )


def _to_epoch(instant: datetime) -> int:
    return int(instant.timestamp())


def _from_epoch(seconds: int) -> datetime:
    return datetime.fromtimestamp(seconds, UTC)
