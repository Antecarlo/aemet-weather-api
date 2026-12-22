"""Turns the body of AEMET's `datos` file into domain readings."""

import json
import math
from datetime import UTC, datetime
from operator import attrgetter

from app.processing.models import Reading


class AemetDataError(ValueError):
    """AEMET returned data this service cannot interpret."""


def parse_readings(payload: bytes) -> list[Reading]:
    """Readings in time order, one per timestamp.

    AEMET sends records unsorted, so ordering is restored here. A repeated timestamp
    keeps the last record seen.
    """
    by_time = {reading.observed_at: reading for reading in map(_to_reading, _records(payload))}
    return sorted(by_time.values(), key=attrgetter("observed_at"))


def _records(payload: bytes) -> list[object]:
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        # AEMET documents ISO-8859-15 but serves UTF-8 (or plain ASCII) in practice.
        text = payload.decode("iso-8859-15")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise AemetDataError("AEMET data is not valid JSON") from error
    if not isinstance(data, list):
        raise AemetDataError("AEMET data is not a list of records")
    return data


def _to_reading(record: object) -> Reading:
    if not isinstance(record, dict):
        raise AemetDataError(f"AEMET record is not an object: {record!r}")
    return Reading(
        observed_at=_observed_at(record.get("fhora")),
        temperature=_measurement(record.get("temp")),
        pressure=_measurement(record.get("pres")),
        wind_speed=_measurement(record.get("vel")),
        # AEMET's quality flag: 1 means the record is known to be bad, 0 means good.
        quality_bad=record.get("qdato") == 1,
    )


def _observed_at(value: object) -> datetime:
    if not isinstance(value, str):
        raise AemetDataError(f"AEMET record has no usable 'fhora': {value!r}")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise AemetDataError(f"AEMET 'fhora' is not a datetime: {value!r}") from error
    if parsed.tzinfo is None:
        raise AemetDataError(f"AEMET 'fhora' has no time zone: {value!r}")
    return parsed.astimezone(UTC)


def _measurement(value: object) -> float | None:
    # AEMET marks a missing value with the string "NaN", and optional keys may be absent;
    # both become None so they are ignored by means and never reach the JSON output.
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    number = float(value)
    return None if math.isnan(number) else number
