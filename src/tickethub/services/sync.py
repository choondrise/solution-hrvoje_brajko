from collections.abc import Mapping

from tickethub.clients.dummyjson import DummyJSONClient, DummyJSONTodo, DummyJSONUser
from tickethub.core.cache import CacheBackend
from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.schemas.sync import SyncResult
from tickethub.services.stats import STATS_CACHE_KEY


class TicketSyncService:
    def __init__(
        self,
        client: DummyJSONClient,
        repository: TicketRepository,
        cache: CacheBackend | None = None,
    ) -> None:
        self._client = client
        self._repository = repository
        self._cache = cache

    async def sync_tickets(self) -> SyncResult:
        todos = await self._client.fetch_todos()
        users = await self._client.fetch_users()
        users_by_id = build_username_lookup(users)

        created = 0
        updated = 0
        skipped = 0

        for todo in todos:
            title = todo.todo.strip()
            if not title:
                skipped += 1
                continue

            ticket = await self._repository.get_by_source_id(todo.id)
            ticket_data = map_todo_to_ticket_data(todo, users_by_id)

            if ticket is None:
                self._repository.add(Ticket(**ticket_data))
                created += 1
            else:
                update_ticket(ticket, ticket_data)
                updated += 1

        await self._repository.commit()
        if created or updated:
            await self._invalidate_stats_cache()
        return SyncResult(created=created, updated=updated, skipped=skipped)


    async def _invalidate_stats_cache(self) -> None:
        if self._cache is not None:
            await self._cache.delete(STATS_CACHE_KEY)


def build_username_lookup(users: list[DummyJSONUser]) -> dict[int, str]:
    return {user.id: user.username for user in users}


def map_status(completed: bool) -> TicketStatus:
    return TicketStatus.CLOSED if completed else TicketStatus.OPEN


def calculate_priority(source_id: int) -> TicketPriority:
    priorities = [TicketPriority.LOW, TicketPriority.MEDIUM, TicketPriority.HIGH]
    return priorities[source_id % len(priorities)]


def map_todo_to_ticket_data(
    todo: DummyJSONTodo,
    users_by_id: Mapping[int, str],
) -> dict[str, object]:
    return {
        "source_id": todo.id,
        "title": todo.todo.strip(),
        "status": map_status(todo.completed),
        "priority": calculate_priority(todo.id),
        "assignee": users_by_id.get(todo.user_id),
        "source_payload": todo.model_dump(by_alias=True),
    }


def update_ticket(ticket: Ticket, ticket_data: dict[str, object]) -> None:
    ticket.title = ticket_data["title"]  # type: ignore[assignment]
    ticket.status = ticket_data["status"]  # type: ignore[assignment]
    ticket.priority = ticket_data["priority"]  # type: ignore[assignment]
    ticket.assignee = ticket_data["assignee"]  # type: ignore[assignment]
    ticket.source_payload = ticket_data["source_payload"]  # type: ignore[assignment]
