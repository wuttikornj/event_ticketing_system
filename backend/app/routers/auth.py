from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentOrganizer
from app.core.security import create_access_token, hash_password, verify_password
from app.db import get_session
from app.models import Organizer
from app.schemas.auth import (
    LoginRequest,
    OrganizerResponse,
    RegisterRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_DUMMY_HASH = hash_password("not-a-real-password")

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.post(
    "/register", response_model=OrganizerResponse, status_code=status.HTTP_201_CREATED
)
async def register(body: RegisterRequest, session: SessionDep) -> OrganizerResponse:
    """Register a new organizer."""
    existing = await session.scalar(
        select(Organizer).where(Organizer.email == body.email)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered in the system",
        )
    organizer = Organizer(
        name=body.name, email=body.email, password_hash=hash_password(body.password)
    )
    session.add(organizer)
    try:
        await session.commit()
    except IntegrityError:
        # Two simultaneous registrations with the same email: the unique constraint wins.
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered in the system",
        ) from None
    await session.refresh(organizer)
    return organizer


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, session: SessionDep) -> TokenResponse:
    """Login an organizer and return an access token."""
    organizer = await session.scalar(
        select(Organizer).where(Organizer.email == body.email)
    )

    password_hash = organizer.password_hash if organizer else _DUMMY_HASH
    password_valid = verify_password(body.password, password_hash)

    if organizer is None or not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_at = create_access_token(organizer.id)
    return TokenResponse(access_token=token, expires_at=expires_at)


@router.get("/me", response_model=OrganizerResponse)
async def get_me(current_organizer: CurrentOrganizer) -> Organizer:
    """Get the currently logged-in organizer."""
    return current_organizer
