"""Service configuration, read from environment variables or the repository's `.env` file."""

from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.clients.aemet.client import AemetConfig
from app.processing.aggregation import OutputOptions
from app.processing.months import FreshnessPolicy

# The `.env` lives at the repository root so docker compose and local runs share it.
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILE, extra="ignore")

    # SecretStr keeps the key out of logs, reprs and error messages.
    aemet_api_key: SecretStr
    aemet_base_url: str = "https://opendata.aemet.es/opendata"
    aemet_timeout_seconds: float = Field(default=10, gt=0)
    aemet_max_retries: int = Field(default=3, ge=0)
    aemet_max_concurrency: int = Field(default=4, ge=1)
    aemet_breaker_failures: int = Field(default=5, ge=1)
    aemet_breaker_cooldown_seconds: float = Field(default=60, gt=0)
    aemet_quota_warning: int = Field(default=50, ge=0)

    database_url: str = "sqlite+aiosqlite:///data/weather.db"

    refresh_enabled: bool = True
    refresh_interval_seconds: int = Field(default=3600, ge=60)
    final_after_days: int = Field(default=400, ge=0)

    max_range_days: int = Field(default=366, ge=1)
    drop_bad_quality: bool = True
    round_decimals: int = Field(default=2, ge=0, le=6)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_format: Literal["json", "text"] = "json"

    def aemet_config(self) -> AemetConfig:
        return AemetConfig(
            base_url=self.aemet_base_url,
            api_key=self.aemet_api_key,
            max_retries=self.aemet_max_retries,
            max_concurrency=self.aemet_max_concurrency,
            breaker_failures=self.aemet_breaker_failures,
            breaker_cooldown_seconds=self.aemet_breaker_cooldown_seconds,
            quota_warning=self.aemet_quota_warning,
        )

    def output_options(self) -> OutputOptions:
        return OutputOptions(drop_bad_quality=self.drop_bad_quality, decimals=self.round_decimals)

    def freshness_policy(self) -> FreshnessPolicy:
        return FreshnessPolicy(
            refresh_interval=timedelta(seconds=self.refresh_interval_seconds),
            final_after=timedelta(days=self.final_after_days),
        )


@lru_cache
def get_settings() -> Settings:
    """Load and validate the settings once; a missing or invalid value stops the app at startup."""
    return Settings()
