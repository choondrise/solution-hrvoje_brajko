from fastapi import APIRouter, Depends, Request

from tickethub.api.dependencies import get_ticket_sync_service
from tickethub.core.rate_limit import limiter
from tickethub.schemas.sync import SyncResult
from tickethub.services.sync import TicketSyncService

router = APIRouter(prefix="/sync", tags=["sync"])
SyncServiceDependency = Depends(get_ticket_sync_service)


@router.post("", response_model=SyncResult)
@limiter.limit("5/minute")
async def sync_tickets(
    request: Request,
    sync_service: TicketSyncService = SyncServiceDependency,
) -> SyncResult:
    return await sync_service.sync_tickets()
