from tickethub.models import TicketPriority, TicketStatus
from tickethub.repositories.tickets import TicketRepository
from tickethub.schemas.stats import TicketStats


class StatsService:
    def __init__(self, repository: TicketRepository) -> None:
        self._repository = repository

    async def get_ticket_stats(self) -> TicketStats:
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
