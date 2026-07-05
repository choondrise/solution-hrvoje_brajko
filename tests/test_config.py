import pytest
from pydantic import ValidationError

from tickethub.core.config import Settings


def test_settings_have_development_defaults() -> None:
    settings = Settings()

    assert settings.app_name == "TicketHub"
    assert settings.environment == "local"
    assert settings.debug is False
    assert settings.database_url == "sqlite+aiosqlite:///./tickethub.db"
    assert str(settings.dummyjson_base_url) == "https://dummyjson.com/"


def test_settings_trim_required_text_values() -> None:
    settings = Settings(app_name="  TicketHub API  ", environment="  test  ")

    assert settings.app_name == "TicketHub API"
    assert settings.environment == "test"


@pytest.mark.parametrize("field_name", ["app_name", "environment"])
def test_settings_reject_empty_required_text_values(field_name: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**{field_name: "   "})


@pytest.mark.parametrize(
    "database_url",
    [
        "sqlite:///./sync_driver.db",
        "postgresql://user:pass@localhost:5432/tickethub",
        "mysql://user:pass@localhost/tickethub",
    ],
)
def test_settings_reject_sync_database_drivers(database_url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(database_url=database_url)


@pytest.mark.parametrize(
    "database_url",
    [
        "sqlite+aiosqlite:///./tickethub.db",
        "sqlite+aiosqlite:///:memory:",
        "postgresql+asyncpg://user:pass@localhost:5432/tickethub",
    ],
)
def test_settings_accept_async_database_drivers(database_url: str) -> None:
    settings = Settings(database_url=database_url)

    assert settings.database_url == database_url


def test_settings_reject_invalid_dummyjson_url() -> None:
    with pytest.raises(ValidationError):
        Settings(dummyjson_base_url="not-a-url")
