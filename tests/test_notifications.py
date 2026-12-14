import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_order_status_change_creates_notification_and_mark_read(
    client: AsyncClient, db_session: AsyncSession
):
    cust_headers = await login_as(client, "customer@mpinge.test")
    before = (await client.get("/api/v1/notifications", headers=cust_headers)).json()

    seller_headers = await login_as(client, "seller@mpinge.test")
    paid_order = (await db_session.execute(select(Order).where(Order.status == "paid"))).scalars().first()
    await client.post(f"/api/v1/admin/orders/{paid_order.id}/fulfill", headers=seller_headers, json={})

    after = (await client.get("/api/v1/notifications", headers=cust_headers)).json()
    assert len(after) == len(before) + 1
    newest = after[0]
    assert paid_order.order_number in newest["title"]
    assert newest["is_read"] is False

    marked = await client.patch(f"/api/v1/notifications/{newest['id']}/read", headers=cust_headers)
    assert marked.status_code == 200
    assert marked.json()["is_read"] is True
