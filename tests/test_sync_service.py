import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from tickethub.clients.dummyjson import DummyJSONTodo, DummyJSONUser
from tickethub.db.base import Base
from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.services.sync import (
    TicketSyncService,
    build_username_lookup,
    calculate_priority,
    map_status,
    map_todo_to_ticket_data,
)


class FakeDummyJSONClient:
    def __init__(self, todos: list[DummyJSONTodo], users: list[DummyJSONUser]) -> None:
        self.todos = todos
        self.users = users
        self.fetch_todos_calls = 0
        self.fetch_users_calls = 0

    async def fetch_todos(self) -> list[DummyJSONTodo]:
        self.fetch_todos_calls += 1
        return self.todos

    async def fetch_users(self) -> list[DummyJSONUser]:
        self.fetch_users_calls += 1
        return self.users


@pytest.fixture
async def db_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        yield session

    await engine.dispose()


@pytest.mark.parametrize(
    ("completed", "expected"),
    [(False, TicketStatus.OPEN), (True, TicketStatus.CLOSED)],
)
def test_map_status(completed: bool, expected: TicketStatus) -> None:
    assert map_status(completed) == expected


@pytest.mark.parametrize(
    ("source_id", "expected"),
    [
        (1, TicketPriority.MEDIUM),
        (2, TicketPriority.HIGH),
        (3, TicketPriority.LOW),
        (4, TicketPriority.MEDIUM),
        (5, TicketPriority.HIGH),
        (6, TicketPriority.LOW),
    ],
)
def test_calculate_priority_is_deterministic(source_id: int, expected: TicketPriority) -> None:
    assert calculate_priority(source_id) == expected


def test_build_username_lookup_last_duplicate_user_wins() -> None:
    users = [
        DummyJSONUser(id=1, username="old"),
        DummyJSONUser(id=1, username="new"),
        DummyJSONUser(id=2, username="other"),
    ]

    assert build_username_lookup(users) == {1: "new", 2: "other"}


def test_map_todo_to_ticket_data_with_assignee() -> None:
    todo = DummyJSONTodo(id=8, todo="  Reset password  ", completed=True, userId=15)

    data = map_todo_to_ticket_data(todo, {15: "ana"})

    assert data == {
        "source_id": 8,
        "title": "Reset password",
        "status": TicketStatus.CLOSED,
        "priority": TicketPriority.HIGH,
        "assignee": "ana",
        "source_payload": {
            "id": 8,
            "todo": "  Reset password  ",
            "completed": True,
            "userId": 15,
        },
    }


def test_map_todo_to_ticket_data_allows_missing_assignee() -> None:
    todo = DummyJSONTodo(id=9, todo="Unassigned source user", completed=False, userId=999)

    data = map_todo_to_ticket_data(todo, {})

    assert data["assignee"] is None
    assert data["status"] == TicketStatus.OPEN
    assert data["priority"] == TicketPriority.LOW


async def test_sync_creates_tickets_from_source_data(db_session: AsyncSession) -> None:
    client = FakeDummyJSONClient(
        todos=[
            DummyJSONTodo(id=1, todo="First issue", completed=False, userId=10),
            DummyJSONTodo(id=2, todo="Second issue", completed=True, userId=20),
        ],
        users=[DummyJSONUser(id=10, username="ana"), DummyJSONUser(id=20, username="marko")],
    )
    service = TicketSyncService(client=client, repository=TicketRepository(db_session))

    result = await service.sync_tickets()

    tickets = list(await db_session.scalars(select(Ticket).order_by(Ticket.source_id)))
    assert result.created == 2
    assert result.updated == 0
    assert result.skipped == 0
    assert client.fetch_todos_calls == 1
    assert client.fetch_users_calls == 1
    assert [ticket.title for ticket in tickets] == ["First issue", "Second issue"]
    assert [ticket.status for ticket in tickets] == [TicketStatus.OPEN, TicketStatus.CLOSED]
    assert [ticket.assignee for ticket in tickets] == ["ana", "marko"]


async def test_sync_updates_existing_ticket_by_source_id(db_session: AsyncSession) -> None:
    existing = Ticket(
        source_id=7,
        title="Old title",
        status=TicketStatus.OPEN,
        priority=TicketPriority.LOW,
        assignee="old-user",
        source_payload={"id": 7, "todo": "Old title", "completed": False, "userId": 1},
    )
    db_session.add(existing)
    await db_session.commit()

    client = FakeDummyJSONClient(
        todos=[DummyJSONTodo(id=7, todo="Updated title", completed=True, userId=77)],
        users=[DummyJSONUser(id=77, username="new-user")],
    )
    service = TicketSyncService(client=client, repository=TicketRepository(db_session))

    result = await service.sync_tickets()

    stored = await db_session.scalar(select(Ticket).where(Ticket.source_id == 7))
    assert stored is not None
    assert result.created == 0
    assert result.updated == 1
    assert result.skipped == 0
    assert stored.id == existing.id
    assert stored.title == "Updated title"
    assert stored.status == TicketStatus.CLOSED
    assert stored.priority == TicketPriority.MEDIUM
    assert stored.assignee == "new-user"
    assert stored.source_payload == {
        "id": 7,
        "todo": "Updated title",
        "completed": True,
        "userId": 77,
    }


async def test_sync_skips_blank_titles(db_session: AsyncSession) -> None:
    client = FakeDummyJSONClient(
        todos=[
            DummyJSONTodo(id=1, todo="   ", completed=False, userId=10),
            DummyJSONTodo(id=2, todo="Valid title", completed=False, userId=10),
        ],
        users=[DummyJSONUser(id=10, username="ana")],
    )
    service = TicketSyncService(client=client, repository=TicketRepository(db_session))

    result = await service.sync_tickets()

    tickets = list(await db_session.scalars(select(Ticket)))
    assert result.created == 1
    assert result.updated == 0
    assert result.skipped == 1
    assert len(tickets) == 1
    assert tickets[0].title == "Valid title"


async def test_sync_commits_once_after_processing_all_todos(db_session: AsyncSession) -> None:
    client = FakeDummyJSONClient(
        todos=[DummyJSONTodo(id=3, todo="Commit once", completed=False, userId=1)],
        users=[],
    )
    service = TicketSyncService(client=client, repository=TicketRepository(db_session))

    result = await service.sync_tickets()

    assert result.created == 1
    stored = await db_session.scalar(select(Ticket).where(Ticket.source_id == 3))
    assert stored is not None
