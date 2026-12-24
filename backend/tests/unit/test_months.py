from datetime import timedelta

import pytest

from app.processing.months import FreshnessPolicy, Month, months_covering, needs_fetch
from tests.factories import utc

POLICY = FreshnessPolicy(refresh_interval=timedelta(hours=1), final_after=timedelta(days=400))


def test_month_boundaries_are_utc_calendar_months() -> None:
    month = Month(2024, 12)

    assert month.start == utc("2024-12-01T00:00:00Z")
    assert month.end == utc("2025-01-01T00:00:00Z")
    assert month.key == "2024-12"
    assert Month.from_key(month.key) == month


def test_month_containing_uses_utc_not_local_time() -> None:
    # 00:30 on 1 March in Madrid is still 28 February in UTC.
    assert Month.containing(utc("2025-03-01T00:30:00+01:00")) == Month(2025, 2)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        ("2025-01-10T00:00:00Z", "2025-01-20T00:00:00Z", ["2025-01"]),
        ("2025-01-10T00:00:00Z", "2025-02-01T00:00:00Z", ["2025-01"]),
        ("2025-01-10T00:00:00Z", "2025-02-01T00:10:00Z", ["2025-01", "2025-02"]),
        (
            "2024-11-15T00:00:00Z",
            "2025-02-15T00:00:00Z",
            ["2024-11", "2024-12", "2025-01", "2025-02"],
        ),
        ("2025-01-10T00:00:00Z", "2025-01-10T00:00:00Z", []),
    ],
)
def test_months_covering_a_half_open_range(start: str, end: str, expected: list[str]) -> None:
    assert [m.key for m in months_covering(utc(start), utc(end))] == expected


def test_never_fetched_month_needs_fetch() -> None:
    assert needs_fetch(Month(2025, 1), None, utc("2025-01-15T00:00:00Z"), POLICY)


def test_recent_copy_is_reused() -> None:
    now = utc("2025-01-15T12:00:00Z")

    assert not needs_fetch(Month(2025, 1), now - timedelta(minutes=59), now, POLICY)


def test_copy_older_than_refresh_interval_is_fetched_again() -> None:
    now = utc("2025-01-15T12:00:00Z")

    assert needs_fetch(Month(2025, 1), now - timedelta(hours=1), now, POLICY)


def test_month_fetched_long_after_it_ended_is_final() -> None:
    month = Month(2024, 1)
    fetched_at = month.end + timedelta(days=400)

    assert not needs_fetch(month, fetched_at, fetched_at + timedelta(days=30), POLICY)


def test_month_fetched_soon_after_it_ended_can_still_fill_in() -> None:
    # AEMET publishes yearly: an empty copy taken a few months later is not final.
    month = Month(2025, 6)
    fetched_at = month.end + timedelta(days=90)

    assert needs_fetch(month, fetched_at, fetched_at + timedelta(hours=2), POLICY)
