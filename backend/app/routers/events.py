from fastapi import APIRouter, Query, status
from sqlalchemy import func, select

from app.core.deps import CurrentOrganizer, OwnedEvent, SessionDep
from app.models import Event, Ticket, TicketStatus
from app.schemas.event import EventCreate, EventDetail, EventResponse
from app.schemas.ticket import IssueTicketsRequest, TicketResponse
from app.services.tickets import issue_tickets, to_ticket_response

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    body: EventCreate, organizer: CurrentOrganizer, session: SessionDep
) -> Event:
    event = Event(
        organizer_id=organizer.id,
        title=body.title,
        venue=body.venue,
        starts_at=body.starts_at,
        ends_at=body.ends_at,
    )
    session.add(event)
    await session.commit()
    await session.refresh(event)
    return event


@router.get("", response_model=list[EventResponse])
async def list_event(organizer: CurrentOrganizer, session: SessionDep) -> list[Event]:
    result = await session.scalars(
        select(Event)
        .where(Event.organizer_id == organizer.id)
        .order_by(Event.starts_at.desc())
    )
    return list(result)


@router.get("/{event_id}", response_model=EventDetail)
async def get_event(event: OwnedEvent, session: SessionDep) -> EventDetail:
    row = (
        await session.execute(
            select(
                func.count(Ticket.id).filter(Ticket.status != TicketStatus.REVOKED),
                func.count(Ticket.id).filter(Ticket.status == TicketStatus.CHECKED_IN),
            ).where(Ticket.event_id == event.id)
        )
    ).one()
    return EventDetail(
        **EventResponse.model_validate(event).model_dump(),
        total_tickets=row[0],
        checked_in_count=row[1],
    )


# issue event ticket
@router.post(
    "/{event_id}/tickets",
    response_model=list[TicketResponse],
    status_code=status.HTTP_201_CREATED,
)
async def issue_event_tickets(
    body: IssueTicketsRequest, event: OwnedEvent, session: SessionDep
) -> list[TicketResponse]:
    tickets = await issue_tickets(session, event, body.tickets)
    await session.commit()
    return [to_ticket_response(event, t) for t in tickets]


@router.get("/{event_id}/tickets", response_model=list[TicketResponse])
async def list_event_tickets(
    event: OwnedEvent,
    session: SessionDep,
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[TicketResponse]:
    stmt = select(Ticket).where(Ticket.event_id == event.id)
    if q:
        stmt = stmt.where(
            Ticket.attendee_name.icontains(q, autoescape=True)
            | Ticket.attendee_email.icontains(q, autoescape=True)
        )
    stmt = stmt.order_by(Ticket.created_at, Ticket.id).limit(limit).offset(offset)
    tickets = await session.scalars(stmt)
    return [to_ticket_response(event, t) for t in tickets]
