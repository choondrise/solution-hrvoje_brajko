import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from tickethub.db.base import Base
from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository


@pytest.fixture
async def db_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        yield session

    await engine.dispose()


async def seed_tickets(session: AsyncSession) -> list[Ticket]:
    tickets = [
        Ticket(title="Alpha login bug", status=TicketStatus.OPEN, priority=TicketPriority.HIGH),
        Ticket(title="Beta billing issue", status=TicketStatus.CLOSED, priority=TicketPriority.LOW),
        Ticket(
            title="Gamma login follow-up",
            status=TicketStatus.OPEN,
            priority=TicketPriority.MEDIUM,
        ),
    ]
    session.add_all(tickets)
    await session.commit()
    return tickets


async def test_repository_lists_tickets_in_id_order(db_session: AsyncSession) -> None:
    await seed_tickets(db_session)
    repository = TicketRepository(db_session)

    tickets = await repository.list(limit=10, offset=0)

    assert [ticket.title for ticket in tickets] == [
        "Alpha login bug",
        "Beta billing issue",
        "Gamma login follow-up",
    ]


async def test_repository_applies_limit_and_offset(db_session: AsyncSession) -> None:
    await seed_tickets(db_session)
    repository = TicketRepository(db_session)

    tickets = await repository.list(limit=1, offset=1)

    assert [ticket.title for ticket in tickets] == ["Beta billing issue"]


async def test_repository_filters_by_status_and_priority(db_session: AsyncSession) -> None:
    await seed_tickets(db_session)
    repository = TicketRepository(db_session)

    tickets = await repository.list(
        limit=10,
        offset=0,
        status=TicketStatus.OPEN,
        priority=TicketPriority.MEDIUM,
    )

    assert [ticket.title for ticket in tickets] == ["Gamma login follow-up"]
    assert await repository.count(status=TicketStatus.OPEN, priority=TicketPriority.MEDIUM) == 1


async def test_repository_search_is_case_insensitive(db_session: AsyncSession) -> None:
    await seed_tickets(db_session)
    repository = TicketRepository(db_session)

    tickets = await repository.search(query="LOGIN", limit=10, offset=0)

    assert [ticket.title for ticket in tickets] == ["Alpha login bug", "Gamma login follow-up"]
    assert await repository.count_search(query="LOGIN") == 2


async def test_repository_get_returns_none_for_missing_ticket(db_session: AsyncSession) -> None:
    repository = TicketRepository(db_session)

    assert await repository.get(999) is None
