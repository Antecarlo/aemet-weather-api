"""Liveness endpoint, used by docker compose and monitoring."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]


@router.get("/health")
async def health() -> HealthResponse:
    """Return `ok` when the service is up and able to answer requests."""
    return HealthResponse(status="ok")
