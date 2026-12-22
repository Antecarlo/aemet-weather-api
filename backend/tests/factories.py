"""Builders for synthetic test data."""

from datetime import UTC, datetime, timedelta

from app.processing.aggregation import OutputOptions
from app.processing.models import Reading

TEN_MINUTES = timedelta(minutes=10)
# Mirrors the settings' defaults, so tests read like production behaviour.
DEFAULT_OPTIONS = OutputOptions(drop_bad_quality=True, decimals=2)


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(UTC)


def reading(
    at: str,
    temperature: float | None = 1.0,
    pressure: float | None = 990.0,
    wind_speed: float | None = 5.0,
    quality_bad: bool = False,
) -> Reading:
    return Reading(utc(at), temperature, pressure, wind_speed, quality_bad)


def readings_every_10_minutes(start: str, end: str) -> list[Reading]:
    """Readings at AEMET's 10-minute steps over the half-open range `[start, end)`.

    The temperature is the number of hours since `start`, so every bucket has its own known
    mean and a reading placed in the wrong bucket changes the result.
    """
    first, stop = utc(start), utc(end)
    current = first
    readings = []
    while current < stop:
        temperature = (current - first) / timedelta(hours=1)
        readings.append(Reading(current, temperature, 990.0, 5.0))
        current += TEN_MINUTES
    return readings
