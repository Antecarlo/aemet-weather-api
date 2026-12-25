"""Request and response models of `GET /v1/weather`."""

import datetime as dt
from typing import Annotated, Literal, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator, model_validator

from app.core.stations import STATIONS
from app.processing.models import MADRID, Aggregation, SeriesPoint
from app.processing.models import Field as WeatherField
from app.processing.timeparse import parse_api_datetime
from app.services.weather import WeatherResult

# Accepts "2026-10-25T02:00:00+01:00", "...Z", or a Madrid wall time without offset.
ApiDatetime = Annotated[dt.datetime, BeforeValidator(parse_api_datetime)]


def _split_commas(values: list[str]) -> list[str]:
    # Both `?station=89064&station=89070` and `?station=89064,89070` are accepted.
    return [part.strip() for value in values for part in value.split(",") if part.strip()]


class WeatherQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    station: list[str] = Field(
        min_length=1,
        description=f"One or more station IDs: {', '.join(STATIONS)}. Repeat it or use commas.",
    )
    start: ApiDatetime = Field(
        description="Start, included. ISO 8601; without an offset it is Europe/Madrid time.",
    )
    end: ApiDatetime = Field(
        description="End, excluded. ISO 8601; without an offset it is Europe/Madrid time.",
    )
    aggregation: Aggregation = Field(
        default=Aggregation.NONE,
        description="none (raw 10-minute readings), hourly, daily or monthly. "
        "Omitted or empty means none.",
    )
    fields: list[WeatherField] = Field(
        default_factory=list,
        description="Fields to return; all of them when omitted. Repeat it or use commas.",
    )

    _split = field_validator("station", "fields", mode="before")(_split_commas)

    @field_validator("aggregation", mode="before")
    @classmethod
    def _empty_means_none(cls, value: object) -> object:
        return Aggregation.NONE if value == "" else value

    @field_validator("station")
    @classmethod
    def _known_stations(cls, stations: list[str]) -> list[str]:
        unknown = [s for s in stations if s not in STATIONS]
        if unknown:
            raise ValueError(
                f"unknown station {', '.join(unknown)}; valid stations: {', '.join(STATIONS)}"
            )
        return list(dict.fromkeys(stations))

    @model_validator(mode="after")
    def _end_after_start(self) -> Self:
        if self.end <= self.start:
            raise ValueError("end must be later than start")
        return self

    def selected_fields(self) -> tuple[WeatherField, ...]:
        return tuple(dict.fromkeys(self.fields)) or tuple(WeatherField)


class DataPoint(BaseModel):
    """One reading or bucket; only the requested fields are present, `count` only if aggregated."""

    datetime: dt.datetime
    temperature: float | None = None
    pressure: float | None = None
    wind_speed: float | None = None
    count: int | None = None


class StationResult(BaseModel):
    station_id: str
    station: str
    data: list[DataPoint]


class WeatherResponse(BaseModel):
    aggregation: Aggregation
    timezone: Literal["Europe/Madrid"]
    start: dt.datetime
    end: dt.datetime
    stale: bool
    results: list[StationResult]

    @classmethod
    def build(cls, query: WeatherQuery, result: WeatherResult) -> Self:
        return cls(
            aggregation=query.aggregation,
            timezone="Europe/Madrid",
            start=query.start.astimezone(MADRID),
            end=query.end.astimezone(MADRID),
            stale=result.stale,
            results=[
                StationResult(
                    station_id=series.station.station_id,
                    station=series.station.name,
                    data=[_data_point(point) for point in series.points],
                )
                for series in result.series
            ],
        )


def _data_point(point: SeriesPoint) -> DataPoint:
    values: dict[str, object] = {"datetime": point.datetime}
    values |= {field.value: value for field, value in point.values.items()}
    if point.count is not None:
        values["count"] = point.count
    # Validated from a dict so that only the keys set here are "set": the route excludes the
    # rest, which keeps unrequested fields out of the output while requested nulls stay in.
    return DataPoint.model_validate(values)
