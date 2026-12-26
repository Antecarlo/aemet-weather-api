from dataclasses import replace

from app.processing.aggregation import OutputOptions, SeriesRequest, build_series
from app.processing.models import Aggregation, Field, Reading
from tests.factories import DEFAULT_OPTIONS, reading, utc

ALL_FIELDS = (Field.TEMPERATURE, Field.PRESSURE, Field.WIND_SPEED)


def _request(
    start: str, end: str, aggregation: Aggregation, fields: tuple[Field, ...] = ALL_FIELDS
) -> SeriesRequest:
    return SeriesRequest(utc(start), utc(end), aggregation, fields)


def _hourly(
    readings: list[Reading], options: OutputOptions = DEFAULT_OPTIONS
) -> list[tuple[float | None, int | None]]:
    request = _request("2025-01-15T10:00:00Z", "2025-01-15T11:00:00Z", Aggregation.HOURLY)
    points = build_series(readings, request, options)
    return [(p.values[Field.TEMPERATURE], p.count) for p in points]


def test_partial_first_bucket_uses_only_readings_in_range() -> None:
    # The example agreed for partial buckets: start at 10:30 inside the 10:00 bucket.
    temperatures = [-2.0, -2.2, -2.4, -1.0, -1.2, -1.4, -0.5, -0.6, -0.7, -0.8, -0.9, -1.0]
    readings = [
        reading(f"2025-01-15T{10 + i // 6:02d}:{i % 6 * 10:02d}:00+01:00", t)
        for i, t in enumerate(temperatures)
    ]
    request = _request("2025-01-15T10:30:00+01:00", "2025-01-15T12:00:00+01:00", Aggregation.HOURLY)

    points = build_series(readings, request, DEFAULT_OPTIONS)

    assert [(p.values[Field.TEMPERATURE], p.count) for p in points] == [(-1.2, 3), (-0.75, 6)]


def test_mean_ignores_missing_values() -> None:
    readings = [
        reading("2025-01-15T10:00:00Z", 1.0),
        reading("2025-01-15T10:10:00Z", None),
        reading("2025-01-15T10:20:00Z", 3.0),
    ]

    assert _hourly(readings) == [(2.0, 3)]  # Mean 2, count 3


def test_bucket_without_values_is_null_with_zero_count() -> None:
    assert _hourly([]) == [(None, 0)]


def test_rows_with_only_missing_values_do_not_count() -> None:
    readings = [reading("2025-01-15T10:00:00Z", None, None, None)]

    assert _hourly(readings) == [(None, 0)]


def test_values_flagged_bad_by_aemet_are_dropped_by_default() -> None:
    readings = [
        reading("2025-01-15T10:00:00Z", 1.0),
        reading("2025-01-15T10:10:00Z", 99.0, quality_bad=True),
    ]

    assert _hourly(readings) == [(1.0, 1)]
    assert _hourly(readings, replace(DEFAULT_OPTIONS, drop_bad_quality=False)) == [(50.0, 2)]


def test_means_are_rounded_to_the_configured_decimals() -> None:
    readings = [reading("2025-01-15T10:00:00Z", 1.0), reading("2025-01-15T10:10:00Z", 1.0 / 3)]

    assert _hourly(readings) == [(0.67, 2)]
    assert _hourly(readings, replace(DEFAULT_OPTIONS, decimals=1)) == [(0.7, 2)]


def test_only_requested_fields_are_returned() -> None:
    request = _request(
        "2025-01-15T10:00:00Z", "2025-01-15T11:00:00Z", Aggregation.HOURLY, (Field.PRESSURE,)
    )

    [point] = build_series([reading("2025-01-15T10:00:00Z")], request, DEFAULT_OPTIONS)

    assert point.values.keys() == {Field.PRESSURE}


def test_none_returns_raw_readings_in_madrid_time_unrounded() -> None:
    readings = [
        reading("2025-01-15T10:10:00Z", 1.0 / 3),
        reading("2025-01-15T10:00:00Z", None),
        reading("2025-01-15T11:00:00Z", 5.0),  # outside the half-open range
    ]
    request = _request("2025-01-15T10:00:00Z", "2025-01-15T11:00:00Z", Aggregation.NONE)

    points = build_series(readings, request, DEFAULT_OPTIONS)

    assert [p.datetime.isoformat() for p in points] == [
        "2025-01-15T11:00:00+01:00",
        "2025-01-15T11:10:00+01:00",
    ]
    assert [p.values[Field.TEMPERATURE] for p in points] == [None, 1.0 / 3]
    # None, not 0 or 1: the response leaves `count` out of raw readings only when it is None.
    assert all(p.count is None for p in points)


def test_monthly_buckets_follow_local_calendar_months() -> None:
    # 23:30 UTC on 31 January is already 1 February in Madrid.
    readings = [reading("2025-01-31T22:30:00Z", 1.0), reading("2025-01-31T23:30:00Z", 9.0)]
    request = _request(
        "2025-01-01T00:00:00+01:00", "2025-03-01T00:00:00+01:00", Aggregation.MONTHLY
    )

    points = build_series(readings, request, DEFAULT_OPTIONS)

    assert [(p.datetime.isoformat(), p.values[Field.TEMPERATURE]) for p in points] == [
        ("2025-01-01T00:00:00+01:00", 1.0),
        ("2025-02-01T00:00:00+01:00", 9.0),
    ]
