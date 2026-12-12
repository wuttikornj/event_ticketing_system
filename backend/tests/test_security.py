import uuid
from datetime import timedelta

import jwt

from app.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_invalid_password():
    assert (
        hash_password("Co4asjd1fowfSDaew!@4#rnfkwje123")
        != "Co4asjd1fowfSDaew!@4#rnfkwje123"
    )


def test_correct_password_verifies():
    hashed = hash_password("Co4asjd1fowfSDaew!@4#rnfkwje123")
    assert verify_password("Co4asjd1fowfSDaew!@4#rnfkwje123", hashed) is True


def test_incorrect_password_fails():
    hashed = hash_password("Co4asjd1fowfSDaew!@4#rnfkwje123")
    assert verify_password("wrongpassword", hashed) is False


def test_garbage_hash_returns_false_instead_of_crashing():
    assert verify_password("password", "not-a-valid-hash") is False
    assert verify_password("password", "") is False


def test_access_token_round_trip():
    organizer_id = uuid.uuid4()
    token, _ = create_access_token(organizer_id)
    assert decode_access_token(token) == organizer_id


def test_expires_at_matches_the_token():
    token, expires_at = create_access_token(uuid.uuid4())
    payload = jwt.decode(
        token, settings.secret_key, algorithms=[settings.jwt_algorithm]
    )
    assert payload["exp"] == int(expires_at.timestamp())


def test_expired_token_is_rejected():
    token, _ = create_access_token(uuid.uuid4(), expires_delta=timedelta(seconds=-1))
    assert decode_access_token(token) is None


def test_token_signed_with_other_key_is_rejected():
    payload = {"sub": str(uuid.uuid4()), "exp": 9999999999}
    forged = jwt.encode(
        payload, "some-other-secret-key-of-enough-length!!", algorithm="HS256"
    )
    assert decode_access_token(forged) is None


def test_unsigned_token_is_rejected():
    payload = {"sub": str(uuid.uuid4()), "exp": 9999999999}
    unsigned = jwt.encode(payload, key=None, algorithm="none")
    assert decode_access_token(unsigned) is None


def test_token_without_expiry_is_rejected():
    payload = {"sub": str(uuid.uuid4())}
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    assert decode_access_token(token) is None


def test_garbage_tokens_are_rejected():
    assert decode_access_token("not.a.token.jwt") is None
    assert decode_access_token("") is None
