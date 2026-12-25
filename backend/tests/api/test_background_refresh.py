"""The refresh loop runs with the real app and stops when the app stops."""

import time

import respx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.conftest import serve_aemet


def test_the_app_refreshes_at_startup_and_stops_cleanly(
    app_settings: Settings, aemet: respx.MockRouter
) -> None:
    envelope = serve_aemet(aemet)
    settings = app_settings.model_copy(update={"refresh_enabled": True})

    with TestClient(create_app(settings)):
        deadline = time.monotonic() + 5
        # The first run starts at startup, in the background: wait for its AEMET calls.
        while envelope.call_count < 2 and time.monotonic() < deadline:
            time.sleep(0.01)

    # One call per station for the current month; leaving the block shut the loop down.
    assert envelope.call_count == 2


def test_the_loop_can_be_turned_off(app_settings: Settings, aemet: respx.MockRouter) -> None:
    envelope = serve_aemet(aemet)

    with TestClient(create_app(app_settings)):
        time.sleep(0.05)

    assert envelope.call_count == 0
