import base64
import binascii
import hashlib
import hmac
import uuid

TOKEN_VERSION = "v1"
SIGNATURE_BYTES = 16


def _base64url_encode(data: bytes) -> str:
    """Encode bytes to a base64url string without padding."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


def _base64url_decode(text: str) -> bytes:
    """Decode a base64url string without padding to bytes."""
    padding = "=" * (-len(text) % 4)  # Add padding if necessary
    return base64.urlsafe_b64decode(text + padding)


def _sign(secret: bytes, event_id: uuid.UUID, ticket_id: uuid.UUID) -> bytes:
    """HMAC over event_id + ticket_id, so a token only works for its own event."""
    message = event_id.bytes + ticket_id.bytes
    return hmac.new(secret, message, hashlib.sha256).digest()[:SIGNATURE_BYTES]


def create_token(secret: bytes, event_id: uuid.UUID, ticket_id: uuid.UUID) -> str:
    """Create a token for a given event and ticket."""
    signature = _sign(secret, event_id, ticket_id)
    return f"{TOKEN_VERSION}.{_base64url_encode(event_id.bytes)}.{_base64url_encode(ticket_id.bytes)}.{_base64url_encode(signature)}"


def parse_token(token: str) -> tuple[uuid.UUID, uuid.UUID, bytes] | None:
    """Return (event_id, ticket_id, signature), or None if malformed."""
    parts = token.split(".")
    if len(parts) != 4 or parts[0] != TOKEN_VERSION:
        return None
    try:
        event_bytes = _base64url_decode(parts[1])
        ticket_bytes = _base64url_decode(parts[2])
        signature = _base64url_decode(parts[3])
        event_id = uuid.UUID(bytes=event_bytes)
        ticket_id = uuid.UUID(bytes=ticket_bytes)
    except (ValueError, binascii.Error):
        return None
    if (
        _base64url_encode(event_bytes) != parts[1]
        or _base64url_encode(ticket_bytes) != parts[2]
        or _base64url_encode(signature) != parts[3]
        or len(signature) != SIGNATURE_BYTES
    ):
        return None
    return event_id, ticket_id, signature


def verify_signature(
    secret: bytes, event_id: uuid.UUID, ticket_id: uuid.UUID, signature: bytes
) -> bool:
    """Check a parsed token against the secret of the event it names."""
    return hmac.compare_digest(signature, _sign(secret, event_id, ticket_id))


def verify_token(secret: bytes, event_id: uuid.UUID, token: str) -> uuid.UUID | None:
    """Return the ticket_id if the token is genuine and belongs to this event, else None."""
    parsed = parse_token(token)
    if parsed is None:
        return None
    token_event_id, ticket_id, signature = parsed
    if token_event_id != event_id:
        return None
    if not verify_signature(secret, event_id, ticket_id, signature):
        return None
    return ticket_id
