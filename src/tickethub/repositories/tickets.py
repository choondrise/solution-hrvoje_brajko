from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tickethub.models import Ticket


class TicketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_source_id(self, source_id: int) -> Ticket | None:
        return await self._session.scalar(select(Ticket).where(Ticket.source_id == source_id))

    def add(self, ticket: Ticket) -> None:
        self._session.add(ticket)

    async def commit(self) -> None:
        await self._session.commit()
