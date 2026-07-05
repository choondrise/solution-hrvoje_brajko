from httpx import ASGITransport, AsyncClient

from tickethub.api.dependencies import get_ticket_sync_service
from tickethub.core.config import Settings
from tickethub.main import create_app
from tickethub.schemas.sync import SyncResult


class FakeSyncService:
    def __init__(self) -> None:
        self.calls = 0

    async def sync_tickets(self) -> SyncResult:
        self.calls += 1
        return SyncResult(created=2, updated=1, skipped=0)


async def test_sync_endpoint_returns_sync_result() -> None:
    settings = Settings(
        app_name="TicketHub Test",
        environment="test",
        debug=False,
        database_url="sqlite+aiosqlite:///:memory:",
        dummyjson_base_url="https://dummyjson.com",
    )
    app = create_app(settings)
    service = FakeSyncService()

    async def override_sync_service() -> FakeSyncService:
        return service

    app.dependency_overrides[get_ticket_sync_service] = override_sync_service
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/sync")

    assert response.status_code == 200
    assert response.json() == {"created": 2, "updated": 1, "skipped": 0}
    assert service.calls == 1


async def test_sync_endpoint_only_accepts_post(client: AsyncClient) -> None:
    response = await client.get("/sync")

    assert response.status_code == 405
