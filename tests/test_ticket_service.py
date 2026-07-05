from tickethub.models import Ticket, TicketPriority, TicketStatus
from tickethub.services.tickets import build_description, to_list_item


def test_build_description_keeps_short_titles() -> None:
    assert build_description("Short title") == "Short title"


def test_build_description_truncates_to_100_characters() -> None:
    title = "x" * 120

    description = build_description(title)

    assert description == "x" * 100
    assert len(description) == 100


def test_to_list_item_maps_ticket_without_source_payload() -> None:
    ticket = Ticket(
        id=42,
        title="Investigate outage",
        status=TicketStatus.OPEN,
        priority=TicketPriority.HIGH,
    )

    item = to_list_item(ticket)

    assert item.id == 42
    assert item.title == "Investigate outage"
    assert item.status == TicketStatus.OPEN
    assert item.priority == TicketPriority.HIGH
    assert item.description == "Investigate outage"
