from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from tickethub.models import TicketPriority, TicketStatus


class TicketListItem(BaseModel):
    id: int
    title: str
    status: TicketStatus
    priority: TicketPriority
    description: str = Field(max_length=100)

    model_config = ConfigDict(from_attributes=True)


class TicketListResponse(BaseModel):
    items: list[TicketListItem]
    limit: int
    offset: int
    total: int


class TicketDetail(BaseModel):
    id: int
    source_id: int | None
    title: str
    status: TicketStatus
    priority: TicketPriority
    assignee: str | None
    source_payload: dict[str, Any] | None

    model_config = ConfigDict(from_attributes=True)
