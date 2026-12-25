"""Application entry point: builds the FastAPI app and wires its parts together."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI

from app.api.middleware import request_context
from app.api.routes import health, weather
from app.clients.aemet.client import AemetClient
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.stations import STATIONS
from app.db.repository import WeatherRepository
from app.db.session import create_engine, create_tables
from app.services.refresh import refresh_forever
from app.services.weather import WeatherService


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the application. A factory keeps tests independent of module-level state.

    Settings are read when the app starts, not when it is built, so importing the app needs
    no configuration; tests pass their own.
    """

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        resolved = settings or get_settings()
        async with _weather_service(resolved) as service, _background_refresh(service, resolved):
            application.state.settings = resolved
            application.state.service = service
            yield

    application = FastAPI(
        title="AEMET Antarctic Weather API",
        version="0.1.0",
        summary="Historical weather data from AEMET's Spanish Antarctic stations.",
        lifespan=lifespan,
    )
    application.middleware("http")(request_context)
    application.include_router(health.router)
    application.include_router(weather.router)
    return application


@asynccontextmanager
async def _weather_service(settings: Settings) -> AsyncIterator[WeatherService]:
    """Everything the service needs, opened at startup and closed at shutdown."""
    configure_logging(settings.log_level, settings.log_format)
    engine = create_engine(settings.database_url)
    try:
        await create_tables(engine)
        repository = WeatherRepository(engine)
        await repository.save_stations(STATIONS.values())
        async with httpx.AsyncClient(timeout=settings.aemet_timeout_seconds) as http:
            yield WeatherService(
                repository,
                AemetClient(http, settings.aemet_config()),
                settings.freshness_policy(),
                settings.output_options(),
            )
    finally:
        await engine.dispose()


@asynccontextmanager
async def _background_refresh(service: WeatherService, settings: Settings) -> AsyncIterator[None]:
    """Runs the refresh loop while the app is up, if enabled; cancels it at shutdown."""
    if not settings.refresh_enabled:
        yield
        return
    task = asyncio.create_task(
        refresh_forever(service, list(STATIONS.values()), settings.refresh_interval_seconds)
    )
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = create_app()
