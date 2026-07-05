import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from tickethub.db.base import Base
from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.schemas.ticket import TicketCreate, TicketUpdate
from tickethub.services.tickets import TicketService


@pytest.fixture
async def db_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        yield session

    await engine.dispose()


async def test_service_creates_local_ticket(db_session: AsyncSession) -> None:
    service = TicketService(TicketRepository(db_session))

    ticket = await service.create_ticket(
        TicketCreate(
            title="Investigate API timeout",
            status=TicketStatus.OPEN,
            priority=TicketPriority.HIGH,
            assignee="ana",
        )
    )

    stored = await db_session.scalar(select(Ticket).where(Ticket.id == ticket.id))
    assert stored is not None
    assert ticket.id is not None
    assert ticket.source_id is None
    assert ticket.source_payload is None
    assert ticket.title == "Investigate API timeout"
    assert ticket.status == TicketStatus.OPEN
    assert ticket.priority == TicketPriority.HIGH
    assert ticket.assignee == "ana"
    assert stored.title == ticket.title


async def test_service_updates_existing_ticket_fields(db_session: AsyncSession) -> None:
    existing = Ticket(
        title="Original",
        status=TicketStatus.OPEN,
        priority=TicketPriority.LOW,
        assignee="old",
    )
    db_session.add(existing)
    await db_session.commit()
    await db_session.refresh(existing)
    service = TicketService(TicketRepository(db_session))

    updated = await service.update_ticket(
        existing.id,
        TicketUpdate(status=TicketStatus.CLOSED, priority=TicketPriority.HIGH, assignee="new"),
    )

    assert updated is not None
    assert updated.id == existing.id
    assert updated.title == "Original"
    assert updated.status == TicketStatus.CLOSED
    assert updated.priority == TicketPriority.HIGH
    assert updated.assignee == "new"


async def test_service_update_can_clear_assignee(db_session: AsyncSession) -> None:
    existing = Ticket(
        title="Assigned",
        status=TicketStatus.OPEN,
        priority=TicketPriority.MEDIUM,
        assignee="ana",
    )
    db_session.add(existing)
    await db_session.commit()
    await db_session.refresh(existing)
    service = TicketService(TicketRepository(db_session))

    updated = await service.update_ticket(existing.id, TicketUpdate(assignee=None))

    assert updated is not None
    assert updated.assignee is None


async def test_service_update_preserves_unspecified_fields(db_session: AsyncSession) -> None:
    existing = Ticket(
        title="Preserve fields",
        status=TicketStatus.OPEN,
        priority=TicketPriority.LOW,
        assignee="ana",
    )
    db_session.add(existing)
    await db_session.commit()
    await db_session.refresh(existing)
    service = TicketService(TicketRepository(db_session))

    updated = await service.update_ticket(existing.id, TicketUpdate(priority=TicketPriority.HIGH))

    assert updated is not None
    assert updated.title == "Preserve fields"
    assert updated.status == TicketStatus.OPEN
    assert updated.priority == TicketPriority.HIGH
    assert updated.assignee == "ana"


async def test_service_update_returns_none_for_missing_ticket(db_session: AsyncSession) -> None:
    service = TicketService(TicketRepository(db_session))

    result = await service.update_ticket(999, TicketUpdate(status=TicketStatus.CLOSED))

    assert result is None
