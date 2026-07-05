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
async def tickets_client() -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        session.add_all(
            [
                Ticket(
                    source_id=101,
                    title="Alpha login bug",
                    status=TicketStatus.OPEN,
                    priority=TicketPriority.HIGH,
                    assignee="ana",
                    source_payload={
                        "id": 101,
                        "todo": "Alpha login bug",
                        "completed": False,
                        "userId": 1,
                    },
                ),
                Ticket(
                    source_id=102,
                    title="Beta billing issue",
                    status=TicketStatus.CLOSED,
                    priority=TicketPriority.LOW,
                    assignee="marko",
                    source_payload={
                        "id": 102,
                        "todo": "Beta billing issue",
                        "completed": True,
                        "userId": 2,
                    },
                ),
                Ticket(
                    source_id=103,
                    title="Gamma login follow-up with a very long title " + "x" * 120,
                    status=TicketStatus.OPEN,
                    priority=TicketPriority.MEDIUM,
                    assignee=None,
                    source_payload={
                        "id": 103,
                        "todo": "Gamma login follow-up",
                        "completed": False,
                        "userId": 999,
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


async def test_list_tickets_returns_paginated_items(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets", params={"limit": 2, "offset": 0})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert body["offset"] == 0
    assert [item["title"] for item in body["items"]] == [
        "Alpha login bug",
        "Beta billing issue",
    ]
    assert set(body["items"][0]) == {"id", "title", "status", "priority", "description"}


async def test_list_tickets_applies_offset(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets", params={"limit": 2, "offset": 1})

    assert response.status_code == 200
    body = response.json()
    assert [item["title"] for item in body["items"]] == [
        "Beta billing issue",
        "Gamma login follow-up with a very long title " + "x" * 120,
    ]


async def test_list_tickets_filters_by_status(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets", params={"status": "closed"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert [item["status"] for item in body["items"]] == ["closed"]
    assert [item["title"] for item in body["items"]] == ["Beta billing issue"]


async def test_list_tickets_filters_by_priority(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets", params={"priority": "medium"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert [item["priority"] for item in body["items"]] == ["medium"]


async def test_list_tickets_combines_status_and_priority_filters(
    tickets_client: AsyncClient,
) -> None:
    response = await tickets_client.get(
        "/tickets",
        params={"status": "open", "priority": "high"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert [item["title"] for item in body["items"]] == ["Alpha login bug"]


async def test_list_tickets_rejects_invalid_status(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets", params={"status": "pending"})

    assert response.status_code == 422


async def test_list_tickets_rejects_invalid_priority(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets", params={"priority": "urgent"})

    assert response.status_code == 422


async def test_list_tickets_rejects_invalid_pagination(tickets_client: AsyncClient) -> None:
    invalid_limit = await tickets_client.get("/tickets", params={"limit": 0})
    invalid_offset = await tickets_client.get("/tickets", params={"offset": -1})
    too_large_limit = await tickets_client.get("/tickets", params={"limit": 101})

    assert invalid_limit.status_code == 422
    assert invalid_offset.status_code == 422
    assert too_large_limit.status_code == 422


async def test_list_ticket_description_is_limited_to_100_chars(
    tickets_client: AsyncClient,
) -> None:
    response = await tickets_client.get("/tickets", params={"priority": "medium"})

    assert response.status_code == 200
    description = response.json()["items"][0]["description"]
    assert len(description) == 100


async def test_get_ticket_returns_detail_with_source_payload(tickets_client: AsyncClient) -> None:
    list_response = await tickets_client.get("/tickets", params={"priority": "high"})
    ticket_id = list_response.json()["items"][0]["id"]

    response = await tickets_client.get(f"/tickets/{ticket_id}")

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "id": ticket_id,
        "source_id": 101,
        "title": "Alpha login bug",
        "status": "open",
        "priority": "high",
        "assignee": "ana",
        "source_payload": {
            "id": 101,
            "todo": "Alpha login bug",
            "completed": False,
            "userId": 1,
        },
    }


async def test_get_ticket_returns_404_for_missing_ticket(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets/999999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Ticket not found"}


async def test_get_ticket_rejects_non_integer_id(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets/not-an-id")

    assert response.status_code == 422


async def test_search_tickets_finds_case_insensitive_title_matches(
    tickets_client: AsyncClient,
) -> None:
    response = await tickets_client.get("/tickets/search", params={"q": "LOGIN"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert [item["title"] for item in body["items"]] == [
        "Alpha login bug",
        "Gamma login follow-up with a very long title " + "x" * 120,
    ]


async def test_search_tickets_applies_pagination(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get(
        "/tickets/search",
        params={"q": "login", "limit": 1, "offset": 1},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 1
    assert body["items"][0]["title"].startswith("Gamma login follow-up")


async def test_search_tickets_returns_empty_result_for_no_matches(
    tickets_client: AsyncClient,
) -> None:
    response = await tickets_client.get("/tickets/search", params={"q": "does-not-exist"})

    assert response.status_code == 200
    assert response.json() == {"items": [], "limit": 20, "offset": 0, "total": 0}


async def test_search_tickets_rejects_missing_query(tickets_client: AsyncClient) -> None:
    response = await tickets_client.get("/tickets/search")

    assert response.status_code == 422


async def test_search_route_is_not_captured_by_ticket_id_route(
    tickets_client: AsyncClient,
) -> None:
    response = await tickets_client.get("/tickets/search", params={"q": "billing"})

    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Beta billing issue"
