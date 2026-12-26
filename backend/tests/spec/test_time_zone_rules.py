"""Specification tests: the challenge's time zone rules and its four daylight-saving examples.

The expected bucket labels are copied word for word from the PDF. The synthetic temperature
is the hours elapsed since the range start, so each mean also proves which readings a bucket
received: hour `k` of the range averages `k + 0.42`.
"""

from app.processing.aggregation import SeriesRequest, build_series
from app.processing.models import Aggregation, Field, SeriesPoint
from tests.factories import DEFAULT_OPTIONS, readings_every_10_minutes, utc


def _series(start: str, end: str, aggregation: Aggregation) -> list[SeriesPoint]:
    readings = readings_every_10_minutes(start, end)
    request = SeriesRequest(utc(start), utc(end), aggregation, (Field.TEMPERATURE,))
    return build_series(readings, request, DEFAULT_OPTIONS)


def _labels(points: list[SeriesPoint]) -> list[str]:
    return [p.datetime.isoformat() for p in points]


def _means(points: list[SeriesPoint]) -> list[float | None]:
    return [p.values[Field.TEMPERATURE] for p in points]


def test_hourly_end_of_summer_time_repeats_the_0200_hour() -> None:
    points = _series("2026-10-25T01:00:00+02:00", "2026-10-25T04:00:00+01:00", Aggregation.HOURLY)

    assert _labels(points) == [
        "2026-10-25T01:00:00+02:00",
        "2026-10-25T02:00:00+02:00",
        "2026-10-25T02:00:00+01:00",
        "2026-10-25T03:00:00+01:00",
    ]
    # The fake temperature rises by 1/6 every 10 minutes, so hour k of the range averages
    # k + (6 - 1) / 2 * 1/6 = k + 0.42. Distinct means show the two 02:00 hours are kept apart.
    assert _means(points) == [0.42, 1.42, 2.42, 3.42]
    assert all(p.count == 6 for p in points)


def test_daily_end_of_summer_time_is_one_row_of_25_hours() -> None:
    [day] = _series("2026-10-24T22:00:00Z", "2026-10-25T23:00:00Z", Aggregation.DAILY)

    assert day.datetime.isoformat() == "2026-10-25T00:00:00+02:00"
    assert day.count == 25 * 6  # 25 hours * 6 measurements/hour
    # The fake temperature rises by 1/6 every 10 minutes, so the mean is halfway between the
    # first and last of the 150 readings: (150 - 1) / 2 * 1/6 = 12.4167.
    assert day.values[Field.TEMPERATURE] == 12.42


def test_daily_start_of_summer_time_is_one_row_of_23_hours() -> None:
    [day] = _series("2026-03-28T23:00:00Z", "2026-03-29T22:00:00Z", Aggregation.DAILY)

    assert day.datetime.isoformat() == "2026-03-29T00:00:00+01:00"
    assert day.count == 23 * 6  # 23 hours * 6 measurements/hour
    # The fake temperature rises by 1/6 every 10 minutes, so the mean is halfway between the
    # first and last of the 138 readings: (138 - 1) / 2 * 1/6 = 11.4167.
    assert day.values[Field.TEMPERATURE] == 11.42


def test_hourly_start_of_summer_time_has_no_0200_bucket() -> None:
    points = _series("2026-03-29T01:00:00+01:00", "2026-03-29T04:00:00+02:00", Aggregation.HOURLY)

    assert _labels(points) == [
        "2026-03-29T01:00:00+01:00",
        "2026-03-29T03:00:00+02:00",
    ]
    # The fake temperature rises by 1/6 every 10 minutes, so hour k of the range averages
    # k + (6 - 1) / 2 * 1/6 = k + 0.42. Consecutive means show no reading is lost.
    assert _means(points) == [0.42, 1.42]
    assert all(p.count == 6 for p in points)


def test_output_datetimes_are_madrid_time_with_offset() -> None:
    points = _series("2026-07-01T12:00:00Z", "2026-07-01T12:20:00Z", Aggregation.NONE)

    assert _labels(points) == ["2026-07-01T14:00:00+02:00", "2026-07-01T14:10:00+02:00"]


def test_daily_buckets_run_from_local_midnight_to_local_midnight() -> None:
    # 23:30 UTC on 14 January is 00:30 on 15 January in Madrid: it belongs to the 15th.
    points = _series("2025-01-14T23:00:00Z", "2025-01-15T23:00:00Z", Aggregation.DAILY)

    assert _labels(points) == ["2025-01-15T00:00:00+01:00"]
    assert points[0].count == 24 * 6  # 24 hours * 6 measurements/hour
    # The fake temperature rises by 1/6 every 10 minutes, so the mean is halfway between the
    # first and last of the 144 readings: (144 - 1) / 2 * 1/6 = 11.9167.
    assert points[0].values[Field.TEMPERATURE] == 11.92
