import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import EmailStatus, TicketStatus
from app.schemas.common import NormalizedEmail


class TicketCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    attendee_name: str = Field(min_length=1, max_length=255)
    attendee_email: NormalizedEmail


class IssueTicketsRequest(BaseModel):
    tickets: list[TicketCreate] = Field(min_length=1, max_length=500)


class TicketResponse(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    attendee_name: str
    attendee_email: str
    status: TicketStatus
    checked_in_at: datetime | None
    email_status: EmailStatus
    token: str
