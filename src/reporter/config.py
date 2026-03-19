"""設定管理（pydantic-settings）."""

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_PERIOD_DAYS = 30
DEFAULT_LOG_LEVEL = "INFO"


class ReporterConfig(BaseSettings):
    """reporter の設定."""

    model_config = SettingsConfigDict(env_prefix="REPORTER_")

    tenant_id: str = ""
    period_days: int = DEFAULT_PERIOD_DAYS
    log_level: str = DEFAULT_LOG_LEVEL
    api_key: str = ""
