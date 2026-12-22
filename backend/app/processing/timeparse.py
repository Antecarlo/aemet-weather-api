"""Turns the API's `start`/`end` strings into unambiguous UTC instants."""

import re
from datetime import UTC, datetime

from app.processing.models import MADRID

# Stricter than `datetime.fromisoformat`, which would also accept dates without a time.
_API_DATETIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})?")


class InvalidDatetimeError(ValueError):
    """The value is not a valid `YYYY-MM-DDTHH:MM:SS[offset]` datetime."""


class NonexistentLocalTimeError(InvalidDatetimeError):
    """The wall-clock time is skipped in Europe/Madrid when summer time starts."""


def parse_api_datetime(text: str) -> datetime:
    """Parse an API datetime and return it as an aware UTC datetime.

    A value with an offset is honoured; one without is Europe/Madrid wall-clock time.
    """
    if not _API_DATETIME.fullmatch(text):
        raise InvalidDatetimeError(
            f"{text!r} is not a datetime in the format YYYY-MM-DDTHH:MM:SS, "
            "optionally followed by an offset such as +02:00 or Z"
        )
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as error:
        raise InvalidDatetimeError(f"{text!r} is not a valid date and time") from error
    if parsed.tzinfo is not None:
        return parsed.astimezone(UTC)
    return _madrid_wall_time_to_utc(parsed)


def _madrid_wall_time_to_utc(wall_time: datetime) -> datetime:
    # fold=0 picks the first occurrence of a wall time that happens twice when summer time
    # ends; callers who mean the second one can send an explicit +01:00 offset.
    instant = wall_time.replace(tzinfo=MADRID, fold=0).astimezone(UTC)
    # A wall time that does not survive the round trip was skipped by the clock change.
    if instant.astimezone(MADRID).replace(tzinfo=None) != wall_time:
        raise NonexistentLocalTimeError(
            f"{wall_time.isoformat()} does not exist in Europe/Madrid (clocks jump forward "
            "one hour when summer time starts); send an offset or another time"
        )
    return instant
