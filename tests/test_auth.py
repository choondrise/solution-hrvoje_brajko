import json

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from tickethub.api.dependencies import get_dummyjson_client
from tickethub.clients.dummyjson import DummyJSONClient
from tickethub.core.config import Settings
from tickethub.main import create_app


async def test_dummyjson_client_login_posts_credentials() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/auth/login"
        assert json.loads(request.read()) == {
            "username": "emilys",
            "password": "secret",
            "expiresInMins": 30,
        }
        return httpx.Response(
            200,
            json={
                "id": 1,
                "username": "emilys",
                "email": "emily@example.com",
                "firstName": "Emily",
                "lastName": "Johnson",
                "gender": "female",
                "image": "https://example.com/avatar.png",
                "accessToken": "jwt-access",
                "refreshToken": "jwt-refresh",
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://dummyjson.test") as client:
        dummyjson = DummyJSONClient("https://dummyjson.test", http_client=client)

        response = await dummyjson.login(
            username="emilys",
            password="secret",
            expires_in_mins=30,
        )

    assert response.username == "emilys"
    assert response.access_token == "jwt-access"
    assert response.refresh_token == "jwt-refresh"


class FakeAuthClient:
    async def login(self, *, username: str, password: str, expires_in_mins: int | None):
        assert username == "emilys"
        assert password == "secret"
        assert expires_in_mins == 30
        return {
            "id": 1,
            "username": "emilys",
            "email": "emily@example.com",
            "accessToken": "jwt-access",
            "refreshToken": "jwt-refresh",
        }


async def test_auth_login_endpoint_returns_dummyjson_tokens() -> None:
    settings = Settings(
        app_name="TicketHub Test",
        environment="test",
        debug=False,
        database_url="sqlite+aiosqlite:///:memory:",
        dummyjson_base_url="https://dummyjson.com",
    )
    app = create_app(settings)
    app.dependency_overrides[get_dummyjson_client] = lambda: FakeAuthClient()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/auth/login",
            json={"username": "emilys", "password": "secret", "expiresInMins": 30},
        )

    assert response.status_code == 200
    assert response.json()["accessToken"] == "jwt-access"
    assert response.json()["refreshToken"] == "jwt-refresh"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"username": "", "password": "secret"},
        {"username": "emilys", "password": ""},
        {"username": "emilys", "password": "secret", "expiresInMins": 0},
    ],
)
async def test_auth_login_endpoint_rejects_invalid_payloads(payload: dict[str, object]) -> None:
    app = create_app(Settings(database_url="sqlite+aiosqlite:///:memory:"))
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/auth/login", json=payload)

    assert response.status_code == 422
