"""Database schema: stations, their 10-minute readings, and which months were fetched.

The schema is normalized (3NF): station details are stored once, readings hold only what
changes every 10 minutes, and nothing is derived from another non-key column.

Classes end in `Row` because the domain has its own `Station` and `Reading` (plain dataclasses
in `app.processing.models`); only the repository sees both and converts one into the other, so
nothing outside `app.db` depends on SQLAlchemy.
"""

from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class StationRow(Base):
    __tablename__ = "stations"

    station_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    latitude: Mapped[float]
    longitude: Mapped[float]
    altitude: Mapped[float]


class ReadingRow(Base):
    __tablename__ = "readings"
    # Rows are stored in primary-key order, so a station's time range is one contiguous read
    # with no extra index.
    __table_args__ = ({"sqlite_with_rowid": False},)

    station_id: Mapped[str] = mapped_column(ForeignKey("stations.station_id"), primary_key=True)
    # Integer seconds since the epoch, UTC: SQLite has no date type, and an integer cannot
    # carry a wrong time zone.
    observed_at: Mapped[int] = mapped_column(primary_key=True)
    temperature: Mapped[float | None]
    pressure: Mapped[float | None]
    wind_speed: Mapped[float | None]
    quality_bad: Mapped[bool]


class FetchedMonthRow(Base):
    """A month requested from AEMET, kept even when it had no data.

    Without the empty months, a month with no data would look "never fetched" and trigger an
    AEMET call on every request.
    """

    __tablename__ = "fetched_months"

    station_id: Mapped[str] = mapped_column(ForeignKey("stations.station_id"), primary_key=True)
    month: Mapped[str] = mapped_column(primary_key=True)
    fetched_at: Mapped[int]
    records_received: Mapped[int]
