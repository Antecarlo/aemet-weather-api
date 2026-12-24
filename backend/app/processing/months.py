"""Calendar months in UTC: the unit in which data is fetched from AEMET and stored."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

_DECEMBER = 12


@dataclass(frozen=True, order=True, slots=True)
class Month:
    year: int
    month: int

    @classmethod
    def from_key(cls, key: str) -> "Month":
        """Inverse of `key`: `"2024-01"` becomes `Month(2024, 1)`."""
        year, month = key.split("-")
        return cls(int(year), int(month))

    @classmethod
    def containing(cls, instant: datetime) -> "Month":
        utc = instant.astimezone(UTC)
        return cls(utc.year, utc.month)

    @property
    def start(self) -> datetime:
        return datetime(self.year, self.month, 1, tzinfo=UTC)

    @property
    def end(self) -> datetime:
        return self.next().start

    @property
    def key(self) -> str:
        return f"{self.year:04d}-{self.month:02d}"

    def next(self) -> "Month":
        if self.month == _DECEMBER:
            return Month(self.year + 1, 1)
        return Month(self.year, self.month + 1)


def months_covering(start: datetime, end: datetime) -> list[Month]:
    """Months that overlap the half-open range `[start, end)`."""
    if end <= start:
        return []
    last = Month.containing(end - timedelta(microseconds=1))
    months = []
    current = Month.containing(start)
    while current <= last:
        months.append(current)
        current = current.next()
    return months


@dataclass(frozen=True, slots=True)
class FreshnessPolicy:
    refresh_interval: timedelta
    final_after: timedelta


def needs_fetch(
    month: Month, fetched_at: datetime | None, now: datetime, policy: FreshnessPolicy
) -> bool:
    """Whether a stored month must be requested from AEMET (again)."""
    if fetched_at is None:
        return True
    if is_final(month, fetched_at, policy):
        return False
    return now - fetched_at >= policy.refresh_interval


def is_final(month: Month, fetched_at: datetime, policy: FreshnessPolicy) -> bool:
    """A copy taken long enough after the month ended can no longer change.

    AEMET publishes in yearly batches, so a month can stay empty for about a year and then
    fill in; only a copy fetched after that window is final.
    """
    return fetched_at - month.end >= policy.final_after
