from tickethub.core.cache import CacheBackend
from tickethub.models import TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.schemas.stats import TicketStats

STATS_CACHE_KEY = "stats:tickets"


class StatsService:
    def __init__(
        self,
        repository: TicketRepository,
        cache: CacheBackend | None = None,
        cache_ttl_seconds: int = 60,
    ) -> None:
        self._repository = repository
        self._cache = cache
        self._cache_ttl_seconds = cache_ttl_seconds

    async def get_ticket_stats(self) -> TicketStats:
        if self._cache is not None:
            cached_stats = await self._cache.get_json(STATS_CACHE_KEY)
            if cached_stats is not None:
                return TicketStats.model_validate(cached_stats)

        stats = await self._build_ticket_stats()
        if self._cache is not None:
            await self._cache.set_json(
                STATS_CACHE_KEY,
                stats.model_dump(),
                self._cache_ttl_seconds,
            )
        return stats

    async def invalidate(self) -> None:
        if self._cache is not None:
            await self._cache.delete(STATS_CACHE_KEY)

    async def _build_ticket_stats(self) -> TicketStats:
        total = await self._repository.count()
        status_counts = await self._repository.count_by_status()
        priority_counts = await self._repository.count_by_priority()

        return TicketStats(
            total=total,
            by_status={status.value: status_counts.get(status, 0) for status in TicketStatus},
            by_priority={
                priority.value: priority_counts.get(priority, 0)
                for priority in TicketPriority
            },
        )
