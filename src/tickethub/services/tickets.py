from tickethub.core.cache import CacheBackend
from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.schemas.ticket import (
    TicketCreate,
    TicketDetail,
    TicketListItem,
    TicketListResponse,
    TicketUpdate,
)
from tickethub.services.stats import STATS_CACHE_KEY


class TicketService:
    def __init__(self, repository: TicketRepository, cache: CacheBackend | None = None) -> None:
        self._repository = repository
        self._cache = cache

    async def list_tickets(
        self,
        *,
        limit: int,
        offset: int,
        status: TicketStatus | None = None,
        priority: TicketPriority | None = None,
    ) -> TicketListResponse:
        tickets = await self._repository.list(
            limit=limit,
            offset=offset,
            status=status,
            priority=priority,
        )
        total = await self._repository.count(status=status, priority=priority)
        return TicketListResponse(
            items=[to_list_item(ticket) for ticket in tickets],
            limit=limit,
            offset=offset,
            total=total,
        )

    async def search_tickets(self, *, query: str, limit: int, offset: int) -> TicketListResponse:
        normalized_query = query.strip()
        tickets = await self._repository.search(
            query=normalized_query,
            limit=limit,
            offset=offset,
        )
        total = await self._repository.count_search(query=normalized_query)
        return TicketListResponse(
            items=[to_list_item(ticket) for ticket in tickets],
            limit=limit,
            offset=offset,
            total=total,
        )

    async def get_ticket(self, ticket_id: int) -> TicketDetail | None:
        ticket = await self._repository.get(ticket_id)
        if ticket is None:
            return None
        return TicketDetail.model_validate(ticket)

    async def create_ticket(self, ticket_create: TicketCreate) -> TicketDetail:
        ticket = Ticket(
            title=ticket_create.title,
            status=ticket_create.status,
            priority=ticket_create.priority,
            assignee=ticket_create.assignee,
            source_id=None,
            source_payload=None,
        )
        self._repository.add(ticket)
        await self._repository.commit()
        await self._invalidate_stats_cache()
        await self._repository.refresh(ticket)
        return TicketDetail.model_validate(ticket)

    async def update_ticket(
        self,
        ticket_id: int,
        ticket_update: TicketUpdate,
    ) -> TicketDetail | None:
        ticket = await self._repository.get(ticket_id)
        if ticket is None:
            return None

        update_data = ticket_update.model_dump(exclude_unset=True)
        for field_name, value in update_data.items():
            setattr(ticket, field_name, value)

        await self._repository.commit()
        await self._invalidate_stats_cache()
        await self._repository.refresh(ticket)
        return TicketDetail.model_validate(ticket)


    async def _invalidate_stats_cache(self) -> None:
        if self._cache is not None:
            await self._cache.delete(STATS_CACHE_KEY)


def to_list_item(ticket: Ticket) -> TicketListItem:
    return TicketListItem(
        id=ticket.id,
        title=ticket.title,
        status=ticket.status,
        priority=ticket.priority,
        description=build_description(ticket.title),
    )


def build_description(title: str) -> str:
    if len(title) <= 100:
        return title
    return title[:100]
