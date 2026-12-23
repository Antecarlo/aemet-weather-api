from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.processing.aggregation import OutputOptions


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # Tests must not depend on the developer's real .env or shell variables.
    monkeypatch.setattr(Settings, "model_config", Settings.model_config | {"env_file": None})
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.setenv("AEMET_API_KEY", "test-key")


def test_defaults_are_the_agreed_values() -> None:
    settings = Settings()

    assert settings.output_options() == OutputOptions(drop_bad_quality=True, decimals=2)
    assert settings.max_range_days == 366
    assert settings.log_format == "json"


def test_output_options_come_from_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROUND_DECIMALS", "3")
    monkeypatch.setenv("DROP_BAD_QUALITY", "false")

    assert Settings().output_options() == OutputOptions(drop_bad_quality=False, decimals=3)


def test_freshness_policy_converts_units(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REFRESH_INTERVAL_SECONDS", "7200")

    policy = Settings().freshness_policy()

    assert policy.refresh_interval == timedelta(hours=2)
    assert policy.final_after == timedelta(days=400)


def test_aemet_config_carries_the_client_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AEMET_MAX_RETRIES", "5")

    config = Settings().aemet_config()

    assert config.max_retries == 5
    assert config.max_concurrency == 4
    assert config.api_key.get_secret_value() == "test-key"


def test_missing_api_key_stops_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AEMET_API_KEY")

    with pytest.raises(ValidationError) as caught:
        Settings()

    [error] = caught.value.errors()
    assert error["loc"] == ("aemet_api_key",)
    assert error["type"] == "missing"


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("-1", "greater_than_equal"),
        ("7", "less_than_equal"),
        ("two", "int_parsing"),
    ],
)
def test_invalid_decimals_are_rejected(
    monkeypatch: pytest.MonkeyPatch, value: str, reason: str
) -> None:
    monkeypatch.setenv("ROUND_DECIMALS", value)

    with pytest.raises(ValidationError) as caught:
        Settings()

    [error] = caught.value.errors()
    assert error["loc"] == ("round_decimals",)
    assert error["type"] == reason


def test_api_key_is_never_shown() -> None:
    settings = Settings()

    assert "test-key" not in repr(settings)
    assert settings.aemet_api_key.get_secret_value() == "test-key"


def test_settings_are_loaded_once_and_reused() -> None:
    get_settings.cache_clear()

    assert get_settings() is get_settings()
