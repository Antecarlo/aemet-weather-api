"""Application entry point: builds the FastAPI app and wires its routes."""

from fastapi import FastAPI

from app.api.routes import health


def create_app() -> FastAPI:
    """Build the application. A factory keeps tests independent of module-level state."""
    application = FastAPI(
        title="AEMET Antarctic Weather API",
        version="0.1.0",
        summary="Historical weather data from AEMET's Spanish Antarctic stations.",
    )
    application.include_router(health.router)
    return application


app = create_app()
