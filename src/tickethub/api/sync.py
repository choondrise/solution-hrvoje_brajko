from fastapi import APIRouter, Depends

from tickethub.api.dependencies import get_ticket_sync_service
from tickethub.schemas.sync import SyncResult
from tickethub.services.sync import TicketSyncService

router = APIRouter(prefix="/sync", tags=["sync"])
SyncServiceDependency = Depends(get_ticket_sync_service)


@router.post("", response_model=SyncResult)
async def sync_tickets(
    sync_service: TicketSyncService = SyncServiceDependency,
) -> SyncResult:
    return await sync_service.sync_tickets()
