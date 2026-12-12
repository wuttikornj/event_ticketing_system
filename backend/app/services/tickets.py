from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, Ticket
from app.schemas.ticket import TicketCreate, TicketResponse
from app.services.tokens import create_token


def ticket_token(event: Event, ticket: Ticket) -> str:
    return create_token(event.secret_key, event.id, ticket.id)


def to_ticket_response(event: Event, ticket: Ticket) -> TicketResponse:
    return TicketResponse(
        id=ticket.id,
        event_id=ticket.event_id,
        attendee_name=ticket.attendee_name,
        attendee_email=ticket.attendee_email,
        status=ticket.status,
        checked_in_at=ticket.checked_in_at,
        email_status=ticket.email_status,
        token=ticket_token(event, ticket),
    )


async def issue_tickets(
    session: AsyncSession, event: Event, items: Sequence[TicketCreate]
) -> list[Ticket]:
    """Create tickets for an event. The caller commits."""
    tickets = [
        Ticket(
            event_id=event.id,
            attendee_name=item.attendee_name,
            attendee_email=item.attendee_email,
        )
        for item in items
    ]
    session.add_all(tickets)
    await session.flush()
    return tickets
