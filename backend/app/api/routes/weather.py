"""`GET /v1/weather`: the one place where service errors become HTTP status codes."""

import logging
import math
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError

from app.clients.aemet.errors import AemetRejectedError, AemetUnavailableError
from app.core.config import Settings
from app.core.stations import STATIONS
from app.processing.aggregation import SeriesRequest
from app.schemas.weather import WeatherQuery, WeatherResponse
from app.services.weather import WeatherService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["weather"])


@router.get(
    "/v1/weather",
    # Leaves out the fields the caller did not ask for, while keeping requested nulls.
    response_model_exclude_unset=True,
    responses={
        status.HTTP_502_BAD_GATEWAY: {"description": "AEMET rejected the request"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "AEMET is unavailable"},
    },
)
async def get_weather(query: Annotated[WeatherQuery, Query()], request: Request) -> WeatherResponse:
    """Weather series per station, in Europe/Madrid time, raw or as hourly, daily or monthly means.

    The range is half-open: `start` is included and `end` is excluded. Aggregated rows carry
    `count`, the number of readings behind each mean, so partial buckets are visible.
    """
    # Built once at startup (see `app.main`) and kept on the app.
    service: WeatherService = request.app.state.service
    settings: Settings = request.app.state.settings
    _check_range(query, timedelta(days=settings.max_range_days))
    series_request = SeriesRequest(
        query.start, query.end, query.aggregation, query.selected_fields()
    )
    stations = [STATIONS[station_id] for station_id in query.station]
    try:
        result = await service.weather(stations, series_request)
    except AemetUnavailableError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AEMET is unavailable and part of the range has never been stored; "
            "try again later",
            headers={"Retry-After": str(math.ceil(error.retry_after_seconds))},
        ) from error
    except AemetRejectedError as error:
        logger.error("AEMET rejected the request", extra={"error": str(error)})
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            detail="AEMET rejected the request; this is a problem on our side",
        ) from error
    return WeatherResponse.build(query, result)


def _check_range(query: WeatherQuery, max_range: timedelta) -> None:
    # Checked here rather than in the query model because the limit is a setting.
    if query.end - query.start > max_range:
        raise RequestValidationError(
            [
                {
                    "type": "value_error",
                    "loc": ("query", "end"),
                    "msg": f"the range must not exceed {max_range.days} days",
                    "input": query.end.isoformat(),
                }
            ]
        )
