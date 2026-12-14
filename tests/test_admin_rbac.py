import pytest
from httpx import AsyncClient
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_supervisor_blocked_from_payouts_settings_staff_catalog(client: AsyncClient):
    headers = await login_as(client, "supervisor@mpinge.test")
    for path in ["/api/v1/admin/payouts", "/api/v1/admin/settings", "/api/v1/admin/staff", "/api/v1/admin/catalog"]:
        res = await client.get(path, headers=headers)
        assert res.status_code == 403, f"Expected 403 for supervisor on {path}, got {res.status_code}"


@pytest.mark.asyncio
async def test_supervisor_can_access_orders_delivery_chat_dashboard(client: AsyncClient):
    headers = await login_as(client, "supervisor@mpinge.test")
    for path in ["/api/v1/admin/dashboard", "/api/v1/admin/orders", "/api/v1/admin/deliveries", "/api/v1/admin/chats"]:
        res = await client.get(path, headers=headers)
        assert res.status_code == 200, f"Expected 200 for supervisor on {path}, got {res.status_code}"
    dash = (await client.get("/api/v1/admin/dashboard", headers=headers)).json()
    assert "financials" not in dash


@pytest.mark.asyncio
async def test_seller_and_developer_can_access_owner_routes(client: AsyncClient):
    for email in ["seller@mpinge.test", "developer@mpinge.test"]:
        headers = await login_as(client, email)
        for path in ["/api/v1/admin/payouts", "/api/v1/admin/settings", "/api/v1/admin/staff", "/api/v1/admin/catalog"]:
            res = await client.get(path, headers=headers)
            assert res.status_code == 200, f"Expected 200 for {email} on {path}"
        dash = (await client.get("/api/v1/admin/dashboard", headers=headers)).json()
        assert "financials" in dash


@pytest.mark.asyncio
async def test_customer_blocked_from_all_admin(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    res = await client.get("/api/v1/admin/orders", headers=headers)
    assert res.status_code == 403
