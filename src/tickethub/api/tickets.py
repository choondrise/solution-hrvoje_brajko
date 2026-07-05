from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from tickethub.api.dependencies import get_ticket_service
from tickethub.core.rate_limit import limiter
from tickethub.models import TicketPriority, TicketStatus
from tickethub.schemas.ticket import TicketCreate, TicketDetail, TicketListResponse, TicketUpdate
from tickethub.services.tickets import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])
TicketServiceDependency = Depends(get_ticket_service)
LimitQuery = Query(default=20, ge=1, le=100)
OffsetQuery = Query(default=0, ge=0)
SearchQuery = Query(min_length=1, max_length=100)


@router.get("/search", response_model=TicketListResponse)
async def search_tickets(
    q: str = SearchQuery,
    limit: int = LimitQuery,
    offset: int = OffsetQuery,
    ticket_service: TicketService = TicketServiceDependency,
) -> TicketListResponse:
    return await ticket_service.search_tickets(query=q, limit=limit, offset=offset)


@router.post("", response_model=TicketDetail, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def create_ticket(
    request: Request,
    ticket_create: TicketCreate,
    response: Response,
    ticket_service: TicketService = TicketServiceDependency,
) -> TicketDetail:
    ticket = await ticket_service.create_ticket(ticket_create)
    response.headers["Location"] = f"/tickets/{ticket.id}"
    return ticket


@router.get("", response_model=TicketListResponse)
async def list_tickets(
    limit: int = LimitQuery,
    offset: int = OffsetQuery,
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
    ticket_service: TicketService = TicketServiceDependency,
) -> TicketListResponse:
    return await ticket_service.list_tickets(
        limit=limit,
        offset=offset,
        status=status,
        priority=priority,
    )


@router.get("/{ticket_id}", response_model=TicketDetail)
async def get_ticket(
    ticket_id: int,
    ticket_service: TicketService = TicketServiceDependency,
) -> TicketDetail:
    ticket = await ticket_service.get_ticket(ticket_id)
    if ticket is None:
        raise ticket_not_found()
    return ticket


@router.patch("/{ticket_id}", response_model=TicketDetail)
@limiter.limit("30/minute")
async def update_ticket(
    request: Request,
    ticket_id: int,
    ticket_update: TicketUpdate,
    ticket_service: TicketService = TicketServiceDependency,
) -> TicketDetail:
    ticket = await ticket_service.update_ticket(ticket_id, ticket_update)
    if ticket is None:
        raise ticket_not_found()
    return ticket


def ticket_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Ticket not found",
    )
