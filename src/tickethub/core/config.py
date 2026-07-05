from functools import lru_cache

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TicketHub"
    environment: str = "local"
    debug: bool = False
    database_url: str = "sqlite+aiosqlite:///./tickethub.db"
    dummyjson_base_url: AnyHttpUrl = Field(default="https://dummyjson.com")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="TICKETHUB_",
        extra="ignore",
    )

    @field_validator("app_name", "environment")
    @classmethod
    def non_empty_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            msg = "value must not be empty"
            raise ValueError(msg)
        return stripped

    @field_validator("database_url")
    @classmethod
    def async_database_url(cls, value: str) -> str:
        if not value.startswith(("sqlite+aiosqlite://", "postgresql+asyncpg://")):
            msg = "database_url must use an async SQLAlchemy driver"
            raise ValueError(msg)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
