"""The whole app over HTTP, with its own SQLite file and a mocked AEMET (respx)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
import respx
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app

AEMET_URL = "https://opendata.aemet.es/opendata"
DATA_FILE_URL = f"{AEMET_URL}/sh/datafile"
REAL_SAMPLE = Path(__file__).parent / "fixtures" / "aemet" / "89064_2024-01-20_with_nan.json"


@pytest.fixture
def app_settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        aemet_api_key=SecretStr("test-key"),
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'weather.db'}",
        # One attempt per call keeps failure tests fast; retries have their own tests.
        aemet_max_retries=0,
        # Off by default so the loop cannot call the mocked AEMET behind a test's back.
        refresh_enabled=False,
    )


@pytest.fixture
def aemet() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture
def api(app_settings: Settings, aemet: respx.MockRouter) -> Iterator[TestClient]:
    # The context manager runs the app's startup and shutdown, like a real server.
    with TestClient(create_app(app_settings)) as client:
        yield client


def serve_aemet(router: respx.MockRouter, data: bytes = b"") -> respx.Route:
    """AEMET answers every month of every station with `data`; returns the envelope route."""
    envelope = router.get(url__startswith=f"{AEMET_URL}/api/antartida/").respond(
        json={"descripcion": "exito", "estado": 200, "datos": DATA_FILE_URL}
    )
    router.get(DATA_FILE_URL).respond(content=data or REAL_SAMPLE.read_bytes())
    return envelope
