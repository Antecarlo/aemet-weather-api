"""Domain types shared by the AEMET client, the database and the aggregation."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from zoneinfo import ZoneInfo

# Every output datetime and every bucket boundary follows Spanish local time.
MADRID = ZoneInfo("Europe/Madrid")


class Field(StrEnum):
    TEMPERATURE = "temperature"
    PRESSURE = "pressure"
    WIND_SPEED = "wind_speed"


class Aggregation(StrEnum):
    NONE = "none"
    HOURLY = "hourly"
    DAILY = "daily"
    MONTHLY = "monthly"


@dataclass(frozen=True, slots=True)
class Station:
    """A weather station"""

    station_id: str
    name: str
    latitude: float
    longitude: float
    altitude: float


@dataclass(frozen=True, slots=True)
class Reading:
    """One 10-minute observation; `observed_at` is timezone-aware UTC."""

    observed_at: datetime
    temperature: float | None
    pressure: float | None
    wind_speed: float | None
    quality_bad: bool = False


@dataclass(frozen=True, slots=True)
class SeriesPoint:
    """One output row: a reading, or a bucket labelled with its start, in Madrid time.

    `count` is the number of readings behind an aggregated value; it lets callers spot
    partial or gappy buckets. It is `None` for unaggregated output.
    """

    datetime: datetime
    values: dict[Field, float | None]
    count: int | None
