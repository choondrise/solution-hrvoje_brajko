from collections.abc import AsyncGenerator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from tickethub.clients.dummyjson import DummyJSONClient
from tickethub.core.cache import CacheBackend
from tickethub.db.session import get_db_session
from tickethub.repositories.tickets import TicketRepository
from tickethub.services.stats import StatsService
from tickethub.services.sync import TicketSyncService
from tickethub.services.tickets import TicketService

DbSessionDependency = Depends(get_db_session)


def get_cache_backend(request: Request) -> CacheBackend:
    return request.app.state.cache


def get_dummyjson_client(request: Request) -> DummyJSONClient:
    settings = request.app.state.settings
    return DummyJSONClient(base_url=str(settings.dummyjson_base_url))


async def get_ticket_repository(
    session: AsyncSession = DbSessionDependency,
) -> AsyncGenerator[TicketRepository, None]:
    yield TicketRepository(session)


TicketRepositoryDependency = Depends(get_ticket_repository)
CacheDependency = Depends(get_cache_backend)


async def get_ticket_service(
    repository: TicketRepository = TicketRepositoryDependency,
    cache: CacheBackend = CacheDependency,
) -> AsyncGenerator[TicketService, None]:
    yield TicketService(repository, cache=cache)


async def get_stats_service(
    request: Request,
    repository: TicketRepository = TicketRepositoryDependency,
    cache: CacheBackend = CacheDependency,
) -> AsyncGenerator[StatsService, None]:
    ttl = request.app.state.settings.cache_ttl_seconds
    yield StatsService(repository, cache=cache, cache_ttl_seconds=ttl)


SyncClientDependency = Depends(get_dummyjson_client)
SyncRepositoryDependency = Depends(get_ticket_repository)


async def get_ticket_sync_service(
    client: DummyJSONClient = SyncClientDependency,
    repository: TicketRepository = SyncRepositoryDependency,
    cache: CacheBackend = CacheDependency,
) -> AsyncGenerator[TicketSyncService, None]:
    yield TicketSyncService(client=client, repository=repository, cache=cache)
