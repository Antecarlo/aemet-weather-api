import json
from pathlib import Path

import pytest

from app.clients.aemet.parser import AemetDataError, parse_readings
from tests.factories import utc

FIXTURES = Path(__file__).parent.parent / "fixtures" / "aemet"


def _payload(*records: object, encoding: str = "utf-8") -> bytes:
    return json.dumps(list(records), ensure_ascii=False).encode(encoding)


def _record(observed_at: object = "2024-01-15T00:00:00Z", **values: object) -> dict[str, object]:
    return {"nombre": "JCI Estacion meteorologica", "fhora": observed_at, "qdato": 0.0} | values


def test_real_aemet_sample_is_sorted_and_maps_missing_values() -> None:
    readings = parse_readings((FIXTURES / "89064_2024-01-20_with_nan.json").read_bytes())

    times = [r.observed_at for r in readings]
    assert times == sorted(times)
    assert times[0] == utc("2024-01-20T17:00:00Z")
    assert readings[0].temperature is not None
    assert any(r.temperature is None for r in readings)


def test_fields_are_mapped_as_the_pdf_specifies() -> None:
    [reading] = parse_readings(_payload(_record(temp=-1.4, pres=987.2, vel=6.1)))

    assert (reading.temperature, reading.pressure, reading.wind_speed) == (-1.4, 987.2, 6.1)


@pytest.mark.parametrize("missing", ["NaN", None, "", float("nan"), True])
def test_unusable_values_become_missing(missing: object) -> None:
    [reading] = parse_readings(_payload(_record(temp=missing, pres=987.2)))

    assert reading.temperature is None
    assert reading.pressure == 987.2


def test_absent_keys_become_missing() -> None:
    [reading] = parse_readings(_payload(_record()))

    assert (reading.temperature, reading.pressure, reading.wind_speed) == (None, None, None)


def test_observation_time_is_converted_to_utc() -> None:
    [reading] = parse_readings(_payload(_record(observed_at="2024-01-15T03:00:00+02:00")))

    assert reading.observed_at == utc("2024-01-15T01:00:00Z")


def test_quality_flag_marks_bad_records() -> None:
    good, bad = parse_readings(
        _payload(_record("2024-01-15T00:00:00Z"), _record("2024-01-15T00:10:00Z", qdato=1.0))
    )

    assert not good.quality_bad
    assert bad.quality_bad


def test_repeated_timestamp_keeps_one_reading() -> None:
    readings = parse_readings(_payload(_record(temp=1.0), _record(temp=2.0)))

    assert [r.temperature for r in readings] == [2.0]


def test_iso_8859_15_payload_is_accepted() -> None:
    # This ISO is mentioned in the AEMET API documentation (but not used in practice for now)
    payload = _payload(_record(nombre="Estación Gabriel de Castilla"), encoding="iso-8859-15")

    assert len(parse_readings(payload)) == 1


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (b"<html>error</html>", "not valid JSON"),
        (b'{"estado": 404}', "not a list"),
        (b"[42]", "not an object"),
        (_payload(_record(observed_at=None)), "no usable 'fhora'"),
        (_payload(_record(observed_at="yesterday")), "not a datetime"),
        (_payload(_record(observed_at="2024-01-15T00:00:00")), "no time zone"),
    ],
)
def test_malformed_data_raises_a_clear_error(payload: bytes, message: str) -> None:
    with pytest.raises(AemetDataError, match=message):
        parse_readings(payload)
