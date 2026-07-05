from functools import lru_cache

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TicketHub"
    environment: str = "local"
    debug: bool = False
    database_url: str = "sqlite+aiosqlite:///./tickethub.db"
    dummyjson_base_url: AnyHttpUrl = Field(default="https://dummyjson.com")
    redis_url: str | None = None
    cache_ttl_seconds: int = 60
    rate_limit_default: str = "100/minute"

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

    @field_validator("redis_url")
    @classmethod
    def redis_url_must_use_redis_scheme(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if not value.startswith(("redis://", "rediss://")):
            msg = "redis_url must use redis:// or rediss://"
            raise ValueError(msg)
        return value

    @field_validator("cache_ttl_seconds")
    @classmethod
    def positive_cache_ttl(cls, value: int) -> int:
        if value < 1:
            msg = "cache_ttl_seconds must be greater than zero"
            raise ValueError(msg)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
