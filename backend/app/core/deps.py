import uuid
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db import get_session
from app.models import Event, Organizer

SessionDep = Annotated[AsyncSession, Depends(get_session)]

bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_organizer(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Organizer:
    if credentials is None:
        raise _unauthorized()
    organizer_id = decode_access_token(credentials.credentials)
    if organizer_id is None:
        raise _unauthorized()
    organizer = await session.get(Organizer, organizer_id)
    if organizer is None:
        raise _unauthorized()
    return organizer


CurrentOrganizer = Annotated[Organizer, Depends(get_current_organizer)]


async def get_owned_event(
    event_id: uuid.UUID,
    organizer: CurrentOrganizer,
    session: SessionDep,
) -> Event:
    event = await session.scalar(
        select(Event).where(Event.id == event_id, Event.organizer_id == organizer.id)
    )
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


OwnedEvent = Annotated[Event, Depends(get_owned_event)]
