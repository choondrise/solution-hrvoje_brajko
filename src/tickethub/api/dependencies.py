from collections.abc import AsyncGenerator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from tickethub.clients.dummyjson import DummyJSONClient
from tickethub.db.session import get_db_session
from tickethub.repositories.tickets import TicketRepository
from tickethub.services.stats import StatsService
from tickethub.services.sync import TicketSyncService
from tickethub.services.tickets import TicketService

DbSessionDependency = Depends(get_db_session)


def get_dummyjson_client(request: Request) -> DummyJSONClient:
    settings = request.app.state.settings
    return DummyJSONClient(base_url=str(settings.dummyjson_base_url))


async def get_ticket_repository(
    session: AsyncSession = DbSessionDependency,
) -> AsyncGenerator[TicketRepository, None]:
    yield TicketRepository(session)


TicketRepositoryDependency = Depends(get_ticket_repository)


async def get_ticket_service(
    repository: TicketRepository = TicketRepositoryDependency,
) -> AsyncGenerator[TicketService, None]:
    yield TicketService(repository)


async def get_stats_service(
    repository: TicketRepository = TicketRepositoryDependency,
) -> AsyncGenerator[StatsService, None]:
    yield StatsService(repository)


SyncClientDependency = Depends(get_dummyjson_client)
SyncRepositoryDependency = Depends(get_ticket_repository)


async def get_ticket_sync_service(
    client: DummyJSONClient = SyncClientDependency,
    repository: TicketRepository = SyncRepositoryDependency,
) -> AsyncGenerator[TicketSyncService, None]:
    yield TicketSyncService(client=client, repository=repository)
