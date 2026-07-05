from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from tickethub.api.dependencies import get_db_session
from tickethub.core.config import Settings
from tickethub.db.base import Base
from tickethub.main import create_app
from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.services.stats import StatsService


@pytest.fixture
async def stats_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        yield session

    await engine.dispose()


async def seed_stats_data(session: AsyncSession) -> None:
    session.add_all(
        [
            Ticket(title="Open high", status=TicketStatus.OPEN, priority=TicketPriority.HIGH),
            Ticket(title="Open low", status=TicketStatus.OPEN, priority=TicketPriority.LOW),
            Ticket(title="Closed high", status=TicketStatus.CLOSED, priority=TicketPriority.HIGH),
        ]
    )
    await session.commit()


async def test_repository_counts_by_status(stats_session: AsyncSession) -> None:
    await seed_stats_data(stats_session)
    repository = TicketRepository(stats_session)

    counts = await repository.count_by_status()

    assert counts == {TicketStatus.OPEN: 2, TicketStatus.CLOSED: 1}


async def test_repository_counts_by_priority(stats_session: AsyncSession) -> None:
    await seed_stats_data(stats_session)
    repository = TicketRepository(stats_session)

    counts = await repository.count_by_priority()

    assert counts == {TicketPriority.LOW: 1, TicketPriority.HIGH: 2}


async def test_stats_service_returns_zeroes_for_missing_groups(stats_session: AsyncSession) -> None:
    await seed_stats_data(stats_session)
    service = StatsService(TicketRepository(stats_session))

    stats = await service.get_ticket_stats()

    assert stats.total == 3
    assert stats.by_status == {"open": 2, "closed": 1}
    assert stats.by_priority == {"low": 1, "medium": 0, "high": 2}


async def test_stats_service_handles_empty_database(stats_session: AsyncSession) -> None:
    service = StatsService(TicketRepository(stats_session))

    stats = await service.get_ticket_stats()

    assert stats.total == 0
    assert stats.by_status == {"open": 0, "closed": 0}
    assert stats.by_priority == {"low": 0, "medium": 0, "high": 0}


@pytest.fixture
async def stats_client() -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as session:
        await seed_stats_data(session)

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


async def test_stats_endpoint_returns_aggregated_ticket_counts(stats_client: AsyncClient) -> None:
    response = await stats_client.get("/stats")

    assert response.status_code == 200
    assert response.json() == {
        "total": 3,
        "by_status": {"open": 2, "closed": 1},
        "by_priority": {"low": 1, "medium": 0, "high": 2},
    }


async def test_stats_endpoint_does_not_accept_post(stats_client: AsyncClient) -> None:
    response = await stats_client.post("/stats")

    assert response.status_code == 405
