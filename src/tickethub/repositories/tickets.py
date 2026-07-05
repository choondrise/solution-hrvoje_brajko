from __future__ import annotations

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tickethub.models import Ticket, TicketPriority, TicketStatus


class TicketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, ticket_id: int) -> Ticket | None:
        return await self._session.get(Ticket, ticket_id)

    async def get_by_source_id(self, source_id: int) -> Ticket | None:
        return await self._session.scalar(select(Ticket).where(Ticket.source_id == source_id))

    async def list(
        self,
        *,
        limit: int,
        offset: int,
        status: TicketStatus | None = None,
        priority: TicketPriority | None = None,
    ) -> list[Ticket]:
        statement = apply_ticket_filters(select(Ticket), status=status, priority=priority)
        statement = statement.order_by(Ticket.id).limit(limit).offset(offset)
        return list(await self._session.scalars(statement))

    async def count(
        self,
        *,
        status: TicketStatus | None = None,
        priority: TicketPriority | None = None,
    ) -> int:
        statement = apply_ticket_filters(
            select(func.count()).select_from(Ticket),
            status=status,
            priority=priority,
        )
        return await self._session.scalar(statement) or 0

    async def search(self, *, query: str, limit: int, offset: int) -> list[Ticket]:
        statement = apply_search_filter(select(Ticket), query=query)
        statement = statement.order_by(Ticket.id).limit(limit).offset(offset)
        return list(await self._session.scalars(statement))

    async def count_search(self, *, query: str) -> int:
        statement = apply_search_filter(select(func.count()).select_from(Ticket), query=query)
        return await self._session.scalar(statement) or 0

    def add(self, ticket: Ticket) -> None:
        self._session.add(ticket)

    async def commit(self) -> None:
        await self._session.commit()

    async def refresh(self, ticket: Ticket) -> None:
        await self._session.refresh(ticket)


def apply_ticket_filters(
    statement: Select[tuple[Ticket]] | Select[tuple[int]],
    *,
    status: TicketStatus | None,
    priority: TicketPriority | None,
) -> Select[tuple[Ticket]] | Select[tuple[int]]:
    if status is not None:
        statement = statement.where(Ticket.status == status)
    if priority is not None:
        statement = statement.where(Ticket.priority == priority)
    return statement


def apply_search_filter(
    statement: Select[tuple[Ticket]] | Select[tuple[int]],
    *,
    query: str,
) -> Select[tuple[Ticket]] | Select[tuple[int]]:
    return statement.where(Ticket.title.ilike(f"%{query}%"))
