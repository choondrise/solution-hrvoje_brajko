from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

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


class TicketCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    status: TicketStatus = TicketStatus.OPEN
    priority: TicketPriority = TicketPriority.MEDIUM
    assignee: str | None = Field(default=None, max_length=100)

    @field_validator("title", "assignee")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        return stripped

    @model_validator(mode="after")
    def title_must_not_be_blank(self) -> "TicketCreate":
        if self.title is None:
            msg = "title must not be blank"
            raise ValueError(msg)
        return self


class TicketUpdate(BaseModel):
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    assignee: str | None = Field(default=None, max_length=100)

    @field_validator("assignee")
    @classmethod
    def strip_assignee(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        return stripped

    @model_validator(mode="after")
    def at_least_one_field_must_be_set(self) -> "TicketUpdate":
        fields_set = self.model_fields_set
        if not fields_set:
            msg = "at least one field must be provided"
            raise ValueError(msg)
        return self
