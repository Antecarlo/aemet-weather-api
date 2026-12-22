import pytest

from app.processing.timeparse import (
    InvalidDatetimeError,
    NonexistentLocalTimeError,
    parse_api_datetime,
)
from tests.factories import utc


@pytest.mark.parametrize(
    ("text", "expected_utc"),
    [
        ("2025-07-01T14:00:00+02:00", "2025-07-01T12:00:00+00:00"),
        ("2025-07-01T12:00:00Z", "2025-07-01T12:00:00+00:00"),
        ("2025-07-01T09:00:00-03:00", "2025-07-01T12:00:00+00:00"),
    ],
)
def test_explicit_offset_is_honoured(text: str, expected_utc: str) -> None:
    assert parse_api_datetime(text) == utc(expected_utc)


@pytest.mark.parametrize(
    ("text", "expected_utc"),
    [
        ("2025-07-01T14:00:00", "2025-07-01T12:00:00+00:00"),  # summer, UTC+2
        ("2025-01-15T14:00:00", "2025-01-15T13:00:00+00:00"),  # winter, UTC+1
    ],
)
def test_value_without_offset_is_madrid_local_time(text: str, expected_utc: str) -> None:
    assert parse_api_datetime(text) == utc(expected_utc)


def test_ambiguous_local_time_takes_the_first_occurrence() -> None:
    assert parse_api_datetime("2026-10-25T02:30:00") == utc("2026-10-25T02:30:00+02:00")


def test_second_occurrence_is_reachable_with_an_offset() -> None:
    assert parse_api_datetime("2026-10-25T02:30:00+01:00") == utc("2026-10-25T01:30:00+00:00")


def test_skipped_local_time_is_rejected() -> None:
    with pytest.raises(NonexistentLocalTimeError, match="does not exist in Europe/Madrid"):
        parse_api_datetime("2026-03-29T02:30:00")


@pytest.mark.parametrize(
    "text",
    ["2025-07-01", "2025-07-01T14:00", "01/07/2025 14:00:00", "2025-07-01 14:00:00", ""],
)
def test_other_formats_are_rejected(text: str) -> None:
    with pytest.raises(InvalidDatetimeError, match="YYYY-MM-DDTHH:MM:SS"):
        parse_api_datetime(text)


def test_impossible_calendar_date_is_rejected() -> None:
    with pytest.raises(InvalidDatetimeError, match="not a valid date"):
        parse_api_datetime("2025-02-30T00:00:00")
