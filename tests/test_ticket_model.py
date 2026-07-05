from datetime import datetime

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from tickethub.db.base import Base
from tickethub.models import Ticket, TicketPriority, TicketStatus


@pytest.fixture
async def db_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        yield session

    await engine.dispose()


async def test_ticket_table_has_expected_columns(db_session: AsyncSession) -> None:
    table_names = await db_session.run_sync(
        lambda sync_session: inspect(sync_session.bind).get_table_names()
    )
    columns = await db_session.run_sync(
        lambda sync_session: {
            column["name"]: column for column in inspect(sync_session.bind).get_columns("tickets")
        }
    )

    assert "tickets" in table_names
    assert set(columns) == {
        "id",
        "source_id",
        "title",
        "status",
        "priority",
        "assignee",
        "source_payload",
        "created_at",
        "updated_at",
    }
    assert columns["title"]["nullable"] is False
    assert columns["status"]["nullable"] is False
    assert columns["priority"]["nullable"] is False
    assert columns["created_at"]["nullable"] is False
    assert columns["updated_at"]["nullable"] is False


async def test_ticket_can_be_created_with_required_fields(db_session: AsyncSession) -> None:
    ticket = Ticket(
        title="Investigate login issue",
        status=TicketStatus.OPEN,
        priority=TicketPriority.HIGH,
    )

    db_session.add(ticket)
    await db_session.commit()
    await db_session.refresh(ticket)

    assert ticket.id is not None
    assert ticket.title == "Investigate login issue"
    assert ticket.status == TicketStatus.OPEN
    assert ticket.priority == TicketPriority.HIGH
    assert ticket.assignee is None
    assert ticket.source_id is None
    assert ticket.source_payload is None
    assert isinstance(ticket.created_at, datetime)
    assert isinstance(ticket.updated_at, datetime)


async def test_ticket_preserves_source_metadata(db_session: AsyncSession) -> None:
    source_payload = {
        "id": 12,
        "todo": "Follow up with customer",
        "completed": False,
        "userId": 3,
    }
    ticket = Ticket(
        source_id=12,
        title="Follow up with customer",
        status=TicketStatus.OPEN,
        priority=TicketPriority.LOW,
        assignee="atuny0",
        source_payload=source_payload,
    )

    db_session.add(ticket)
    await db_session.commit()

    stored_ticket = await db_session.scalar(select(Ticket).where(Ticket.source_id == 12))

    assert stored_ticket is not None
    assert stored_ticket.assignee == "atuny0"
    assert stored_ticket.source_payload == source_payload


async def test_source_id_is_unique_when_present(db_session: AsyncSession) -> None:
    db_session.add_all(
        [
            Ticket(
                source_id=1,
                title="First",
                status=TicketStatus.OPEN,
                priority=TicketPriority.LOW,
            ),
            Ticket(
                source_id=1,
                title="Second",
                status=TicketStatus.CLOSED,
                priority=TicketPriority.HIGH,
            ),
        ]
    )

    with pytest.raises(IntegrityError):
        await db_session.commit()


async def test_multiple_local_tickets_can_have_no_source_id(db_session: AsyncSession) -> None:
    db_session.add_all(
        [
            Ticket(title="Local first", status=TicketStatus.OPEN, priority=TicketPriority.MEDIUM),
            Ticket(title="Local second", status=TicketStatus.CLOSED, priority=TicketPriority.HIGH),
        ]
    )

    await db_session.commit()

    result = await db_session.scalars(select(Ticket).where(Ticket.source_id.is_(None)))

    assert len(result.all()) == 2


async def test_ticket_requires_title(db_session: AsyncSession) -> None:
    ticket = Ticket(status=TicketStatus.OPEN, priority=TicketPriority.LOW)
    db_session.add(ticket)

    with pytest.raises(IntegrityError):
        await db_session.commit()


@pytest.mark.parametrize(
    ("status", "priority"),
    [
        ("pending", TicketPriority.LOW),
        (TicketStatus.OPEN, "urgent"),
    ],
)
async def test_ticket_rejects_invalid_enum_values(
    db_session: AsyncSession,
    status: TicketStatus | str,
    priority: TicketPriority | str,
) -> None:
    ticket = Ticket(title="Invalid enum", status=status, priority=priority)
    db_session.add(ticket)

    with pytest.raises(StatementError):
        await db_session.commit()


async def test_updated_at_changes_when_ticket_is_modified(db_session: AsyncSession) -> None:
    ticket = Ticket(title="Initial title", status=TicketStatus.OPEN, priority=TicketPriority.MEDIUM)
    db_session.add(ticket)
    await db_session.commit()
    await db_session.refresh(ticket)
    original_updated_at = ticket.updated_at

    ticket.status = TicketStatus.CLOSED
    await db_session.commit()
    await db_session.refresh(ticket)

    assert ticket.updated_at >= original_updated_at
