from typing import Annotated

from pydantic import AfterValidator, EmailStr


def _normalize_email(email: str) -> str:
    return email.strip().lower()


NormalizedEmail = Annotated[EmailStr, AfterValidator(_normalize_email)]
