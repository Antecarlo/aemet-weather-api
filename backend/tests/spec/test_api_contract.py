"""Specification tests: the PDF's endpoint rules (R4, R5, R6.a, R7), checked over HTTP."""

from typing import Any

import respx
from fastapi.testclient import TestClient

from tests.conftest import serve_aemet

# 18:00 to 18:20 in Madrid on 20 January 2024: two real 10-minute readings.
RAW = {
    "station": "89064",
    "start": "2024-01-20T18:00:00",
    "end": "2024-01-20T18:20:00",
    "aggregation": "none",
}


def _results(api: TestClient, **params: str) -> Any:
    response = api.get("/v1/weather", params=RAW | params)
    assert response.status_code == 200, response.text
    return response.json()["results"]


def test_r4a_offset_and_madrid_wall_time_mean_the_same_instant(
    api: TestClient, aemet: respx.MockRouter
) -> None:
    serve_aemet(aemet)

    with_offset = _results(api, start="2024-01-20T17:00:00Z", end="2024-01-20T17:20:00+00:00")

    assert with_offset == _results(api)


def test_r4b_both_antarctic_stations_are_accepted(api: TestClient, aemet: respx.MockRouter) -> None:
    serve_aemet(aemet)

    [juan_carlos, gabriel] = _results(api, station="89064,89070")

    assert juan_carlos["station"] == "JCI Estacion meteorologica"
    assert gabriel["station"] == "GdC Estacion meteorologica"


def test_r4d_r5_all_three_fields_with_the_pdf_names_when_none_are_requested(
    api: TestClient, aemet: respx.MockRouter
) -> None:
    serve_aemet(aemet)

    [first, _] = _results(api)[0]["data"]

    assert first == {
        "datetime": "2024-01-20T18:00:00+01:00",
        "temperature": 3.3,
        "pressure": 979.7,
        "wind_speed": 3.5,
    }


def test_r6a_r7a_raw_output_is_10_minute_readings_in_madrid_time(
    api: TestClient, aemet: respx.MockRouter
) -> None:
    serve_aemet(aemet)

    data = _results(api)[0]["data"]

    assert [row["datetime"] for row in data] == [
        "2024-01-20T18:00:00+01:00",
        "2024-01-20T18:10:00+01:00",
    ]


def test_r7c_results_are_returned_per_station(api: TestClient, aemet: respx.MockRouter) -> None:
    serve_aemet(aemet)

    results = _results(api, station="89070,89064", aggregation="hourly")

    assert [r["station_id"] for r in results] == ["89070", "89064"]
    assert all(len(r["data"]) == 1 for r in results)
