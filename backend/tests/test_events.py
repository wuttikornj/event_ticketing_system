from app.services.tokens import parse_token
from httpx import AsyncClient
from tests.conftest import register_and_login

EVENT = {
    "title": "Winter Gala 2026",
    "venue": "London National Gallery",
    "starts_at": "2026-12-20T19:00:00Z",
    "ends_at": "2026-12-20T23:00:00Z",
}
TICKETS = {
    "tickets": [
        {"attendee_name": "Jane Doe", "attendee_email": "Jane@Example.com"},
        {"attendee_name": "John Doe", "attendee_email": "John@example.com"},
    ]
}


async def create_event(client: AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post("/events", json=EVENT, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


async def test_create_event_requires_auth(client: AsyncClient):
    response = await client.post("/events", json=EVENT)
    assert response.status_code == 401


async def test_event_response_never_contains_the_secret(
    client: AsyncClient, auth_headers
):
    response = await client.post("/events", json=EVENT, headers=auth_headers)
    assert "secret_key" not in response.json()


async def test_end_before_start_is_rejected(client: AsyncClient, auth_headers):
    bad = {**EVENT, "ends_at": "2026-12-20T18:00:00Z"}
    response = await client.post("/events", json=bad, headers=auth_headers)
    assert response.status_code == 422


async def test_time_without_timezone_is_rejected(client: AsyncClient, auth_headers):
    bad = {**EVENT, "starts_at": "2026-12-20T19:00:00"}
    response = await client.post("/events", json=bad, headers=auth_headers)
    assert response.status_code == 422


async def test_issue_tickets_returns_valid_tokens(client: AsyncClient, auth_headers):
    event_id = await create_event(client, auth_headers)
    response = await client.post(
        f"/events/{event_id}/tickets", json=TICKETS, headers=auth_headers
    )
    assert response.status_code == 201
    tickets = response.json()
    assert len(tickets) == 2
    assert tickets[0]["attendee_email"] == "jane@example.com"
    for ticket in tickets:
        parsed = parse_token(ticket["token"])
        assert parsed is not None
        token_event_id, token_ticket_id, _ = parsed
        assert str(token_event_id) == event_id
        assert str(token_ticket_id) == ticket["id"]


async def test_event_detail_counts_tickets(client: AsyncClient, auth_headers):
    event_id = await create_event(client, auth_headers)
    await client.post(f"/events/{event_id}/tickets", json=TICKETS, headers=auth_headers)
    response = await client.get(f"/events/{event_id}", headers=auth_headers)
    assert response.json()["total_tickets"] == 2
    assert response.json()["checked_in_count"] == 0


async def test_search_tickets(client: AsyncClient, auth_headers):
    event_id = await create_event(client, auth_headers)
    await client.post(f"/events/{event_id}/tickets", json=TICKETS, headers=auth_headers)
    response = await client.get(
        f"/events/{event_id}/tickets", params={"q": "Jane"}, headers=auth_headers
    )
    names = [t["attendee_name"] for t in response.json()]
    assert names == ["Jane Doe"]


async def test_other_organizer_cannot_see_or_use_my_event(
    client: AsyncClient, auth_headers
):
    event_id = await create_event(client, auth_headers)
    intruder = await register_and_login(client, email="intruder@example.com")

    assert (
        await client.get(f"/events/{event_id}", headers=intruder)
    ).status_code == 404
    assert (
        await client.get(f"/events/{event_id}/tickets", headers=intruder)
    ).status_code == 404
    issued = await client.post(
        f"/events/{event_id}/tickets", json=TICKETS, headers=intruder
    )
    assert issued.status_code == 404
    assert (await client.get("/events", headers=intruder)).json() == []
