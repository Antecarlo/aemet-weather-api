"""Aggregation buckets on the Europe/Madrid clock, correct on 23- and 25-hour days."""

from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta

import pandas as pd

from app.processing.models import MADRID, Aggregation

_HOUR = timedelta(hours=1)


def bucket_starts(start: datetime, end: datetime, aggregation: Aggregation) -> list[datetime]:
    """Start of every bucket overlapping `[start, end)`, in Madrid time.

    A bucket that starts before `start` is included: it is the partial first bucket.
    """
    generators = {
        Aggregation.HOURLY: _hours,
        Aggregation.DAILY: _days,
        Aggregation.MONTHLY: _months,
    }
    return list(generators[aggregation](start, end))


def bucket_keys(index: pd.DatetimeIndex, aggregation: Aggregation) -> pd.DatetimeIndex:
    """UTC start of the bucket each timestamp of a UTC index falls into."""
    if aggregation is Aggregation.HOURLY:
        # Madrid's offsets are whole hours, so UTC hours are exactly the local hours;
        # flooring in UTC also keeps the two 02:00 hours of late October apart.
        return index.floor("h")
    wall_clock = index.tz_convert(MADRID).tz_localize(None)
    floored = (
        wall_clock.normalize()
        if aggregation is Aggregation.DAILY
        else wall_clock.to_period("M").to_timestamp()
    )
    # Local midnight never falls in a clock change in Madrid (changes happen at 02:00-03:00),
    # so turning it back into an instant is never ambiguous.
    return floored.tz_localize(MADRID).tz_convert(UTC)


def _hours(start: datetime, end: datetime) -> Iterator[datetime]:
    current = start.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    while current < end:
        yield current.astimezone(MADRID)
        current += _HOUR


def _days(start: datetime, end: datetime) -> Iterator[datetime]:
    day = start.astimezone(MADRID).date()
    while (label := _local_midnight(day)) < end:
        yield label
        day += timedelta(days=1)


def _months(start: datetime, end: datetime) -> Iterator[datetime]:
    first = start.astimezone(MADRID).date().replace(day=1)
    while (label := _local_midnight(first)) < end:
        yield label
        first = (first + timedelta(days=32)).replace(day=1)


def _local_midnight(day: date) -> datetime:
    return datetime.combine(day, time(), tzinfo=MADRID)
