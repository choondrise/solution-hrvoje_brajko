import pytest
from pydantic import ValidationError

from tickethub.models import TicketPriority, TicketStatus
from tickethub.schemas.ticket import TicketCreate, TicketUpdate


def test_ticket_create_defaults_status_priority_and_assignee() -> None:
    payload = TicketCreate(title="Investigate checkout failure")

    assert payload.title == "Investigate checkout failure"
    assert payload.status == TicketStatus.OPEN
    assert payload.priority == TicketPriority.MEDIUM
    assert payload.assignee is None


def test_ticket_create_strips_title_and_assignee() -> None:
    payload = TicketCreate(title="  Clean title  ", assignee="  ana  ")

    assert payload.title == "Clean title"
    assert payload.assignee == "ana"


@pytest.mark.parametrize("title", ["", "   "])
def test_ticket_create_rejects_blank_title(title: str) -> None:
    with pytest.raises(ValidationError):
        TicketCreate(title=title)


def test_ticket_create_rejects_long_title() -> None:
    with pytest.raises(ValidationError):
        TicketCreate(title="x" * 256)


def test_ticket_create_rejects_long_assignee() -> None:
    with pytest.raises(ValidationError):
        TicketCreate(title="Valid", assignee="x" * 101)


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "Valid", "status": "pending"},
        {"title": "Valid", "priority": "urgent"},
    ],
)
def test_ticket_create_rejects_invalid_enums(payload: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        TicketCreate.model_validate(payload)


def test_ticket_update_accepts_single_status_field() -> None:
    payload = TicketUpdate(status=TicketStatus.CLOSED)

    assert payload.status == TicketStatus.CLOSED
    assert payload.model_dump(exclude_unset=True) == {"status": TicketStatus.CLOSED}


def test_ticket_update_allows_clearing_assignee() -> None:
    payload = TicketUpdate(assignee=None)

    assert payload.model_fields_set == {"assignee"}
    assert payload.model_dump(exclude_unset=True) == {"assignee": None}


def test_ticket_update_strips_blank_assignee_to_none() -> None:
    payload = TicketUpdate(assignee="   ")

    assert payload.assignee is None
    assert payload.model_dump(exclude_unset=True) == {"assignee": None}


def test_ticket_update_rejects_empty_payload() -> None:
    with pytest.raises(ValidationError):
        TicketUpdate()


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "pending"},
        {"priority": "urgent"},
        {"assignee": "x" * 101},
    ],
)
def test_ticket_update_rejects_invalid_payloads(payload: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        TicketUpdate.model_validate(payload)
