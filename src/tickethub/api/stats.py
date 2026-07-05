from fastapi import APIRouter, Depends, Request

from tickethub.api.dependencies import get_stats_service
from tickethub.core.rate_limit import limiter
from tickethub.schemas.stats import TicketStats
from tickethub.services.stats import StatsService

router = APIRouter(prefix="/stats", tags=["stats"])
StatsServiceDependency = Depends(get_stats_service)


@router.get("", response_model=TicketStats)
@limiter.limit("60/minute")
async def get_stats(
    request: Request,
    stats_service: StatsService = StatsServiceDependency,
) -> TicketStats:
    return await stats_service.get_ticket_stats()
