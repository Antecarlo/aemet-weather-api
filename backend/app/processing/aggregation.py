"""Builds the output series for one station: raw readings or bucket means."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

import pandas as pd

from app.processing.buckets import bucket_keys, bucket_starts
from app.processing.models import MADRID, Aggregation, Field, Reading, SeriesPoint


@dataclass(frozen=True, slots=True)
class SeriesRequest:
    """What to build; `start` and `end` are UTC and the range is half-open."""

    start: datetime
    end: datetime
    aggregation: Aggregation
    fields: tuple[Field, ...]


@dataclass(frozen=True, slots=True)
class OutputOptions:
    """How values are presented; built from the settings, which own the defaults."""

    drop_bad_quality: bool
    decimals: int


def build_series(
    readings: Sequence[Reading], request: SeriesRequest, options: OutputOptions
) -> list[SeriesPoint]:
    frame = _readings_frame(readings, request, options.drop_bad_quality)
    if request.aggregation is Aggregation.NONE:
        return _raw_points(frame, request.fields)
    return _bucket_points(frame, request, options.decimals)


def _readings_frame(
    readings: Sequence[Reading], request: SeriesRequest, drop_bad_quality: bool
) -> pd.DataFrame:
    columns = [field.value for field in request.fields]
    index = pd.DatetimeIndex([r.observed_at for r in readings], tz=UTC)
    frame = pd.DataFrame(
        {field.value: [getattr(r, field.value) for r in readings] for field in request.fields},
        index=index,
        columns=columns,
        dtype="float64",
    )
    if drop_bad_quality:
        # Values AEMET itself flags as bad are treated as missing rather than averaged in.
        frame.loc[[r.quality_bad for r in readings], columns] = float("nan")
    in_range = (index >= pd.Timestamp(request.start)) & (index < pd.Timestamp(request.end))
    selected: pd.DataFrame = frame[in_range]
    return selected.sort_index()


def _raw_points(frame: pd.DataFrame, fields: tuple[Field, ...]) -> list[SeriesPoint]:
    madrid_times = pd.DatetimeIndex(frame.index).tz_convert(MADRID)
    return [
        SeriesPoint(
            datetime=timestamp.to_pydatetime(),
            values={field: _optional(row[field.value]) for field in fields},
            count=None,
        )
        for timestamp, (_, row) in zip(madrid_times, frame.iterrows(), strict=True)
    ]


def _bucket_points(frame: pd.DataFrame, request: SeriesRequest, decimals: int) -> list[SeriesPoint]:
    labels = bucket_starts(request.start, request.end, request.aggregation)
    label_keys = pd.DatetimeIndex([label.astimezone(UTC) for label in labels])
    groups = bucket_keys(pd.DatetimeIndex(frame.index), request.aggregation)
    means = frame.groupby(groups).mean().reindex(label_keys)
    # A reading counts when it has at least one requested value, so a bucket whose rows are
    # all missing reports 0 like an empty one.
    counts = frame.notna().any(axis=1).groupby(groups).sum().reindex(label_keys, fill_value=0)
    return [
        SeriesPoint(
            datetime=label,
            values={field: _optional(row[field.value], decimals) for field in request.fields},
            count=int(count),
        )
        for label, (_, row), count in zip(labels, means.iterrows(), counts, strict=True)
    ]


def _optional(value: object, decimals: int | None = None) -> float | None:
    if not isinstance(value, int | float) or pd.isna(value):
        return None
    return float(value) if decimals is None else round(float(value), decimals)
