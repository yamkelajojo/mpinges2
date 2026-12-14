import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_returns_jwt_and_customer_role(client: AsyncClient):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Amahle Ndlovu", "email": "amahle@example.com", "password": "secretpassword"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["access_token"]
    assert data["user"]["role"] == "customer"
    assert data["user"]["email"] == "amahle@example.com"

    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Amahle Ndlovu"


@pytest.mark.asyncio
async def test_oauth2_token_flow_and_invalid_password(client: AsyncClient):
    res = await client.post(
        "/api/v1/auth/token",
        data={"username": "customer@mpinge.test", "password": "password"},
    )
    assert res.status_code == 200
    assert res.json()["token_type"] == "bearer"

    bad = await client.post(
        "/api/v1/auth/token",
        data={"username": "customer@mpinge.test", "password": "wrong"},
    )
    assert bad.status_code == 401


@pytest.mark.asyncio
async def test_duplicate_registration_rejected(client: AsyncClient):
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Dup", "email": "customer@mpinge.test", "password": "password123"},
    )
    assert res.status_code == 409


@pytest.mark.asyncio
async def test_me_requires_auth(client: AsyncClient):
    res = await client.get("/api/v1/auth/me")
    assert res.status_code == 401
