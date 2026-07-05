from httpx import ASGITransport, AsyncClient

from tickethub.api.dependencies import get_dummyjson_client
from tickethub.core.config import Settings
from tickethub.main import create_app


class FastAuthClient:
    async def login(self, *, username: str, password: str, expires_in_mins: int | None):
        return {
            "id": 1,
            "username": username,
            "email": "emily@example.com",
            "accessToken": "jwt-access",
            "refreshToken": "jwt-refresh",
        }


async def test_rate_limiter_is_attached_to_app_state() -> None:
    app = create_app(Settings(database_url="sqlite+aiosqlite:///:memory:"))

    assert hasattr(app.state, "limiter")


async def test_auth_login_rate_limit_eventually_returns_429() -> None:
    app = create_app(Settings(database_url="sqlite+aiosqlite:///:memory:"))
    app.dependency_overrides[get_dummyjson_client] = lambda: FastAuthClient()
    transport = ASGITransport(app=app, client=("203.0.113.10", 1234))

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        responses = [
            await client.post(
                "/auth/login",
                json={"username": "emilys", "password": "secret"},
            )
            for _ in range(12)
        ]

    assert [response.status_code for response in responses[:10]] == [200] * 10
    assert responses[10].status_code == 429
