"""HTTP behaviour of `GET /v1/weather`: validation, errors, headers and storage."""

import json
import logging

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from tests.conftest import AEMET_URL, serve_aemet

# 18:00 to 20:00 in Madrid on 20 January 2024 (17:00 to 19:00 UTC), covered by the real sample.
PARAMS = {
    "station": "89064",
    "start": "2024-01-20T18:00:00",
    "end": "2024-01-20T20:00:00",
    "aggregation": "hourly",
    "fields": "temperature",
}


def test_hourly_means_from_real_aemet_data(api: TestClient, aemet: respx.MockRouter) -> None:
    serve_aemet(aemet)

    response = api.get("/v1/weather", params=PARAMS)

    assert response.status_code == 200
    assert response.json() == {
        "aggregation": "hourly",
        "timezone": "Europe/Madrid",
        "start": "2024-01-20T18:00:00+01:00",
        "end": "2024-01-20T20:00:00+01:00",
        "stale": False,
        "results": [
            {
                "station_id": "89064",
                "station": "JCI Estacion meteorologica",
                "data": [
                    {"datetime": "2024-01-20T18:00:00+01:00", "temperature": 2.92, "count": 6},
                    # Every reading in this hour is "NaN" at AEMET: null, with count 0.
                    {"datetime": "2024-01-20T19:00:00+01:00", "temperature": None, "count": 0},
                ],
            }
        ],
    }


def test_a_second_request_is_answered_from_the_database(
    api: TestClient, aemet: respx.MockRouter
) -> None:
    envelope = serve_aemet(aemet)
    api.get("/v1/weather", params=PARAMS)

    api.get("/v1/weather", params=PARAMS)

    assert envelope.call_count == 1


def test_stations_and_fields_also_accept_comma_lists(
    api: TestClient, aemet: respx.MockRouter
) -> None:
    serve_aemet(aemet)

    response = api.get(
        "/v1/weather",
        params=PARAMS | {"station": "89064,89070", "fields": "temperature,pressure"},
    )

    body = response.json()
    assert [r["station_id"] for r in body["results"]] == ["89064", "89070"]
    assert set(body["results"][0]["data"][0]) == {"datetime", "temperature", "pressure", "count"}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"station": "99999"}, "valid stations: 89064, 89070"),
        ({"start": "2024-01-20"}, "is not a datetime in the format"),
        ({"start": "2026-03-29T02:30:00"}, "does not exist in Europe/Madrid"),
        ({"end": "2024-01-20T17:00:00"}, "end must be later than start"),
        ({"start": "2023-01-01T00:00:00"}, "must not exceed 366 days"),
        ({"aggregation": "weekly"}, "'none', 'hourly', 'daily' or 'monthly'"),
        ({"fields": "humidity"}, "'temperature', 'pressure' or 'wind_speed'"),
        ({"stations": "89064"}, "Extra inputs are not permitted"),
    ],
    ids=[
        "unknown-station",
        "date-without-time",
        "nonexistent-local-time",
        "end-before-start",
        "range-too-long",
        "unknown-aggregation",
        "unknown-field",
        "misspelt-parameter",
    ],
)
def test_invalid_input_is_rejected_with_a_clear_message(
    api: TestClient, change: dict[str, str], message: str
) -> None:
    response = api.get("/v1/weather", params=PARAMS | change)

    assert response.status_code == 422
    assert message in json.dumps(response.json()["detail"])


@pytest.mark.parametrize("aggregation", [None, ""], ids=["omitted", "empty"])
def test_missing_aggregation_returns_the_raw_readings(
    api: TestClient, aemet: respx.MockRouter, aggregation: str | None
) -> None:
    serve_aemet(aemet)
    params = {k: v for k, v in PARAMS.items() if k != "aggregation"}
    if aggregation is not None:
        params["aggregation"] = aggregation

    body = api.get("/v1/weather", params=params | {"end": "2024-01-20T18:20:00"}).json()

    assert body["aggregation"] == "none"
    assert body["results"][0]["data"] == [
        {"datetime": "2024-01-20T18:00:00+01:00", "temperature": 3.3},
        {"datetime": "2024-01-20T18:10:00+01:00", "temperature": 3.2},
    ]


def test_station_is_required(api: TestClient) -> None:
    params = {k: v for k, v in PARAMS.items() if k != "station"}

    response = api.get("/v1/weather", params=params)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "station"]


def test_aemet_down_with_nothing_stored_is_503_with_retry_after(
    api: TestClient, aemet: respx.MockRouter
) -> None:
    aemet.get(url__startswith=AEMET_URL).respond(503)

    response = api.get("/v1/weather", params=PARAMS)

    assert response.status_code == 503
    assert response.headers["Retry-After"] == "60"


def test_aemet_rejecting_our_key_is_502(
    api: TestClient, aemet: respx.MockRouter, caplog: pytest.LogCaptureFixture
) -> None:
    aemet.get(url__startswith=AEMET_URL).mock(return_value=httpx.Response(401))

    response = api.get("/v1/weather", params=PARAMS)

    assert response.status_code == 502
    assert "AEMET rejected the request" in caplog.messages


def test_every_response_carries_a_new_request_id(api: TestClient) -> None:
    first = api.get("/health").headers["X-Request-ID"]
    second = api.get("/health").headers["X-Request-ID"]

    assert len(first) == 32
    assert first != second


@pytest.mark.parametrize(
    ("sent", "kept"),
    [("trace-42.a_b", True), ("has spaces", False), ("x" * 129, False)],
)
def test_a_caller_request_id_is_reused_only_if_safe(api: TestClient, sent: str, kept: bool) -> None:
    returned = api.get("/health", headers={"X-Request-ID": sent}).headers["X-Request-ID"]

    assert (returned == sent) is kept


def test_each_request_is_logged_once_without_the_query_string(
    api: TestClient, aemet: respx.MockRouter, caplog: pytest.LogCaptureFixture
) -> None:
    serve_aemet(aemet)
    caplog.set_level(logging.INFO)

    api.get("/v1/weather", params=PARAMS)

    [record] = [r for r in caplog.records if r.message == "Request handled"]
    assert record.__dict__["path"] == "/v1/weather"
    assert record.__dict__["status"] == 200
