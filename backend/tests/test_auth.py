from httpx import AsyncClient

PASSWORD = "a-long-test-password"


async def test_register_returns_organizer_without_password(client: AsyncClient):
    response = await client.post(
        "/auth/register",
        json={"email": "wttkrn@Example.com", "name": "Zen", "password": PASSWORD},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "wttkrn@example.com"
    assert "password" not in body and "password_hash" not in body


async def test_duplicate_email_is_rejected(client: AsyncClient):
    payload = {"email": "wttkrn@Example.com", "name": "Zen", "password": PASSWORD}
    await client.post("/auth/register", json=payload)
    response = await client.post("/auth/register", json=payload)
    assert response.status_code == 400


async def test_login_is_case_insensitive_on_email(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "wttkrn@Example.com", "name": "Zen", "password": PASSWORD},
    )
    response = await client.post(
        "/auth/login", json={"email": "WTTKRN@example.com", "password": PASSWORD}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert "expires_at" in response.json()


async def test_wrong_password_and_unknown_email_look_the_same(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "wttkrn@Example.com", "name": "Zen", "password": PASSWORD},
    )
    wrong_password = await client.post(
        "/auth/login",
        json={"email": "wttkrn@Example.com", "password": "not-the-password"},
    )
    unknown_email = await client.post(
        "/auth/login",
        json={"email": "nobody@example.com", "password": "not-the-password"},
    )
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


async def test_me_requires_a_token(client: AsyncClient):
    response = await client.get("/auth/me")
    assert response.status_code == 401


async def test_me_returns_current_organizer(
    client: AsyncClient, auth_headers: dict[str, str]
):
    response = await client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "org@example.com"


async def test_garbage_token_is_rejected(client: AsyncClient):
    response = await client.get(
        "/auth/me", headers={"Authorization": "Bearer not-a-token"}
    )
    assert response.status_code == 401
