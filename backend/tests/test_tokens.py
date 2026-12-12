import uuid

import pytest

from app.services.tokens import (
    create_token,
    parse_token,
    verify_signature,
    verify_token,
)

SECRET = b"a" * 32
OTHER_SECRET = b"b" * 32


def make_ids() -> tuple[uuid.UUID, uuid.UUID]:
    return uuid.uuid4(), uuid.uuid4()


def test_valid_token_verifies():
    event_id, ticket_id = make_ids()
    token = create_token(SECRET, event_id, ticket_id)
    assert verify_token(SECRET, event_id, token) == ticket_id


def test_invalid_token_deterministic():
    event_id, ticket_id = make_ids()
    assert create_token(SECRET, event_id, ticket_id) == create_token(
        SECRET, event_id, ticket_id
    )


def test_token_is_short():
    event_id, ticket_id = make_ids()
    assert len(create_token(SECRET, event_id, ticket_id)) == 71


def test_parse_returns_event_and_ticket_ids():
    event_id, ticket_id = make_ids()
    token = create_token(SECRET, event_id, ticket_id)
    parsed = parse_token(token)
    assert parsed is not None
    parsed_event_id, parsed_ticket_id, signature = parsed
    assert parsed_event_id == event_id
    assert parsed_ticket_id == ticket_id
    assert verify_signature(SECRET, parsed_event_id, parsed_ticket_id, signature)


def test_wrong_secret_fails():
    event_id, ticket_id = make_ids()
    token = create_token(SECRET, event_id, ticket_id)
    assert verify_token(OTHER_SECRET, event_id, token) is None


def test_token_from_other_event_fails():
    event_id, ticket_id = make_ids()
    token = create_token(SECRET, event_id, ticket_id)
    assert verify_token(SECRET, uuid.uuid4(), token) is None


def test_rewriting_event_id_in_token_fails():
    """An attacker swaps in another event's ID but cannot fix the signature."""
    event_id, ticket_id = make_ids()
    other_event_id = uuid.uuid4()
    version, _, tid, signature = create_token(SECRET, event_id, ticket_id).split(".")
    other_event_part = create_token(SECRET, other_event_id, ticket_id).split(".")[1]
    forged = f"{version}.{other_event_part}.{tid}.{signature}"
    assert verify_token(SECRET, other_event_id, forged) is None


def test_tampered_ticket_id_fails():
    event_id, ticket_id = make_ids()
    token = create_token(SECRET, event_id, ticket_id)
    version, eid, _tid, signature = token.split(".")
    forged_token = create_token(SECRET, event_id, uuid.uuid4()).split(".")[1]
    assert (
        verify_token(SECRET, event_id, f"{version}.{eid}.{forged_token}.{signature}")
        is None
    )


def test_tampered_signature_fails():
    event_id, ticket_id = make_ids()
    token = create_token(SECRET, event_id, ticket_id)
    version, eid, tid, signature = token.split(".")
    flipped_signature = ("A" if signature[0] != "A" else "B") + signature[1:]
    assert (
        verify_token(SECRET, event_id, f"{version}.{eid}.{tid}.{flipped_signature}")
        is None
    )


@pytest.mark.parametrize(
    "garbage",
    [
        "",
        "hello",
        "v1.only-two",
        "v2.abc.def",
        "v1..",
        "v1.!!!.???",
        "a.b.c.d",
        "https://example.com/ticket",
        "v1." + "A" * 22 + "." + "A" * 5,
    ],
)
def test_malformed_token_fails(garbage):
    assert parse_token(garbage) is None
    assert verify_token(SECRET, uuid.uuid4(), garbage) is None
