from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from tickethub.api.dependencies import get_db_session
from tickethub.core.config import Settings
from tickethub.db.base import Base
from tickethub.main import create_app
from tickethub.models import Ticket, TicketPriority, TicketStatus


@pytest.fixture
async def write_client() -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        session.add_all(
            [
                Ticket(
                    title="Existing open ticket",
                    status=TicketStatus.OPEN,
                    priority=TicketPriority.LOW,
                    assignee="ana",
                ),
                Ticket(
                    source_id=55,
                    title="Synced source ticket",
                    status=TicketStatus.CLOSED,
                    priority=TicketPriority.HIGH,
                    assignee="marko",
                    source_payload={
                        "id": 55,
                        "todo": "Synced source ticket",
                        "completed": True,
                        "userId": 2,
                    },
                ),
            ]
        )
        await session.commit()

    settings = Settings(
        app_name="TicketHub Test",
        environment="test",
        debug=False,
        database_url="sqlite+aiosqlite:///:memory:",
        dummyjson_base_url="https://dummyjson.com",
    )
    app = create_app(settings)

    async def override_db_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db_session
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    await engine.dispose()


async def test_create_ticket_returns_201_location_and_persisted_detail(
    write_client: AsyncClient,
) -> None:
    response = await write_client.post(
        "/tickets",
        json={
            "title": "  Investigate failed payment  ",
            "status": "open",
            "priority": "high",
            "assignee": "  iva  ",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert response.headers["location"] == f"/tickets/{body['id']}"
    assert body == {
        "id": body["id"],
        "source_id": None,
        "title": "Investigate failed payment",
        "status": "open",
        "priority": "high",
        "assignee": "iva",
        "source_payload": None,
    }

    get_response = await write_client.get(f"/tickets/{body['id']}")
    assert get_response.status_code == 200
    assert get_response.json() == body


async def test_create_ticket_uses_defaults(write_client: AsyncClient) -> None:
    response = await write_client.post("/tickets", json={"title": "Default fields"})

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "open"
    assert body["priority"] == "medium"
    assert body["assignee"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 256},
        {"title": "Valid", "status": "pending"},
        {"title": "Valid", "priority": "urgent"},
        {"title": "Valid", "assignee": "x" * 101},
    ],
)
async def test_create_ticket_rejects_invalid_payloads(
    write_client: AsyncClient,
    payload: dict[str, str],
) -> None:
    response = await write_client.post("/tickets", json=payload)

    assert response.status_code == 422


async def test_patch_ticket_updates_allowed_fields_and_persists(
    write_client: AsyncClient,
) -> None:
    list_response = await write_client.get("/tickets", params={"priority": "low"})
    ticket_id = list_response.json()["items"][0]["id"]

    response = await write_client.patch(
        f"/tickets/{ticket_id}",
        json={"status": "closed", "priority": "high", "assignee": "  luka  "},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == ticket_id
    assert body["title"] == "Existing open ticket"
    assert body["status"] == "closed"
    assert body["priority"] == "high"
    assert body["assignee"] == "luka"

    get_response = await write_client.get(f"/tickets/{ticket_id}")
    assert get_response.status_code == 200
    assert get_response.json() == body


async def test_patch_ticket_can_clear_assignee(write_client: AsyncClient) -> None:
    list_response = await write_client.get("/tickets", params={"priority": "low"})
    ticket_id = list_response.json()["items"][0]["id"]

    response = await write_client.patch(f"/tickets/{ticket_id}", json={"assignee": None})

    assert response.status_code == 200
    assert response.json()["assignee"] is None


async def test_patch_synced_ticket_preserves_source_payload(write_client: AsyncClient) -> None:
    list_response = await write_client.get("/tickets", params={"priority": "high"})
    ticket_id = list_response.json()["items"][0]["id"]

    response = await write_client.patch(f"/tickets/{ticket_id}", json={"status": "open"})

    assert response.status_code == 200
    body = response.json()
    assert body["source_id"] == 55
    assert body["source_payload"] == {
        "id": 55,
        "todo": "Synced source ticket",
        "completed": True,
        "userId": 2,
    }
    assert body["status"] == "open"


async def test_patch_ticket_returns_404_for_missing_ticket(write_client: AsyncClient) -> None:
    response = await write_client.patch("/tickets/9999", json={"status": "closed"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Ticket not found"}


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": "Not allowed"},
        {"status": "pending"},
        {"priority": "urgent"},
        {"assignee": "x" * 101},
    ],
)
async def test_patch_ticket_rejects_invalid_payloads(
    write_client: AsyncClient,
    payload: dict[str, str],
) -> None:
    list_response = await write_client.get("/tickets", params={"priority": "low"})
    ticket_id = list_response.json()["items"][0]["id"]

    response = await write_client.patch(f"/tickets/{ticket_id}", json=payload)

    assert response.status_code == 422


async def test_patch_ticket_rejects_non_integer_id(write_client: AsyncClient) -> None:
    response = await write_client.patch("/tickets/not-an-id", json={"status": "closed"})

    assert response.status_code == 422


async def test_created_ticket_appears_in_list_and_search(write_client: AsyncClient) -> None:
    create_response = await write_client.post(
        "/tickets",
        json={"title": "Searchable local ticket", "priority": "medium"},
    )
    ticket_id = create_response.json()["id"]

    list_response = await write_client.get("/tickets", params={"priority": "medium"})
    search_response = await write_client.get("/tickets/search", params={"q": "searchable"})

    assert ticket_id in [item["id"] for item in list_response.json()["items"]]
    assert search_response.json()["items"] == [
        {
            "id": ticket_id,
            "title": "Searchable local ticket",
            "status": "open",
            "priority": "medium",
            "description": "Searchable local ticket",
        }
    ]


async def test_write_operations_are_committed_to_database(write_client: AsyncClient) -> None:
    create_response = await write_client.post("/tickets", json={"title": "Committed local"})
    ticket_id = create_response.json()["id"]
    await write_client.patch(f"/tickets/{ticket_id}", json={"status": "closed"})

    response = await write_client.get(f"/tickets/{ticket_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "closed"
