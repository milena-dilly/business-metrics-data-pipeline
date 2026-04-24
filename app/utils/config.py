from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    postgres_host: str = Field(default="localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="business_metrics", alias="POSTGRES_DB")
    postgres_user: str = Field(default="metrics_user", alias="POSTGRES_USER")
    postgres_password: str = Field(default="metrics_password", alias="POSTGRES_PASSWORD")
    source_csv_path: Path = Field(
        default=ROOT_DIR / "app" / "data" / "sales_transactions.csv",
        alias="SOURCE_CSV_PATH",
    )
    api_enabled: bool = Field(default=False, alias="API_ENABLED")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    raw_schema: str = Field(default="raw", alias="RAW_SCHEMA")
    analytics_schema: str = Field(default="analytics", alias="ANALYTICS_SCHEMA")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
    )

    @property
    def sqlalchemy_database_uri(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
