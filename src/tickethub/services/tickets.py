from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.schemas.ticket import TicketDetail, TicketListItem, TicketListResponse


class TicketService:
    def __init__(self, repository: TicketRepository) -> None:
        self._repository = repository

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
