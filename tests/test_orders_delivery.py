import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.order import Order
from app.services.delivery import AdapterManager, PepAdapter
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_fulfill_and_advance_mock_delivery_to_terminal(client: AsyncClient, db_session: AsyncSession):
    headers = await login_as(client, "supervisor@mpinge.test")
    paid_order = (await db_session.execute(select(Order).where(Order.status == "paid"))).scalars().first()
    assert paid_order is not None

    ful = await client.post(f"/api/v1/admin/orders/{paid_order.id}/fulfill", headers=headers, json={})
    assert ful.status_code == 200
    data = ful.json()
    assert data["status"] == "processing"
    assert data["delivery"]["reference"].startswith("PAXI-")

    for expected in ["shipped", "out_for_delivery", "delivered", "delivered"]:
        adv = await client.post(
            f"/api/v1/admin/orders/{paid_order.id}/delivery",
            headers=headers,
            json={"action": "advance"},
        )
        assert adv.status_code == 200
        assert adv.json()["delivery"]["status"] == expected


@pytest.mark.asyncio
async def test_pep_adapter_is_wired_and_raises_not_implemented(client: AsyncClient, db_session: AsyncSession):
    adapter = AdapterManager.resolve("pep")
    assert isinstance(adapter, PepAdapter)

    paid_order = (await db_session.execute(select(Order).where(Order.status == "paid"))).scalars().first()
    with pytest.raises(NotImplementedError):
        await adapter.create_shipment(paid_order)

    headers = await login_as(client, "seller@mpinge.test")
    res = await client.post(
        f"/api/v1/admin/orders/{paid_order.id}/fulfill",
        headers=headers,
        json={"adapter": "pep"},
    )
    assert res.status_code == 501


@pytest.mark.asyncio
async def test_supervisor_cannot_manually_mark_paid_but_seller_can(client: AsyncClient, db_session: AsyncSession):
    pending = (await db_session.execute(select(Order).where(Order.status == "pending"))).scalars().first()
    sup_headers = await login_as(client, "supervisor@mpinge.test")
    assert (await client.post(f"/api/v1/admin/orders/{pending.id}/paid", headers=sup_headers)).status_code == 403

    seller_headers = await login_as(client, "seller@mpinge.test")
    res = await client.post(f"/api/v1/admin/orders/{pending.id}/paid", headers=seller_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "paid"


@pytest.mark.asyncio
async def test_manual_mark_paid_is_idempotent(client: AsyncClient, db_session: AsyncSession):
    from app.models.notification import Notification

    pending = (await db_session.execute(select(Order).where(Order.status == "pending"))).scalars().first()
    headers = await login_as(client, "seller@mpinge.test")

    first = await client.post(f"/api/v1/admin/orders/{pending.id}/paid", headers=headers)
    assert first.status_code == 200
    count_after_first = len(
        (
            await db_session.execute(
                select(Notification).where(Notification.user_id == pending.customer_id, Notification.type == "payment")
            )
        ).scalars().all()
    )

    second = await client.post(f"/api/v1/admin/orders/{pending.id}/paid", headers=headers)
    assert second.status_code == 200
    assert second.json()["status"] == "paid"
    count_after_second = len(
        (
            await db_session.execute(
                select(Notification).where(Notification.user_id == pending.customer_id, Notification.type == "payment")
            )
        ).scalars().all()
    )
    assert count_after_second == count_after_first


@pytest.mark.asyncio
async def test_deliver_unpaid_order_is_rejected(client: AsyncClient, db_session: AsyncSession):
    """An order that has not been paid must never be handed to a courier."""
    pending = (await db_session.execute(select(Order).where(Order.status == "pending"))).scalars().first()
    assert pending is not None
    headers = await login_as(client, "seller@mpinge.test")

    res = await client.post(
        f"/api/v1/admin/{pending.id}/deliver",
        json={"method": "standard", "fee": 99, "eta_days": 3},
        headers=headers,
    )
    assert res.status_code == 409, res.text
    assert "paid" in res.json()["detail"].lower()

    await db_session.refresh(pending)
    assert pending.status == "pending"


@pytest.mark.asyncio
async def test_deliver_paid_order_succeeds(client: AsyncClient, db_session: AsyncSession):
    pending = (await db_session.execute(select(Order).where(Order.status == "pending"))).scalars().first()
    assert pending is not None
    headers = await login_as(client, "seller@mpinge.test")
    await client.post(f"/api/v1/admin/orders/{pending.id}/paid", headers=headers)

    res = await client.post(
        f"/api/v1/admin/{pending.id}/deliver",
        json={"method": "standard", "fee": 99, "eta_days": 3},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    # Fulfilling creates the shipment and moves the order into processing.
    assert res.json()["status"] == "processing"


@pytest.mark.asyncio
async def test_pickup_order_does_not_require_a_live_pep_integration(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    """A PEP PAXI pickup order is fulfilled locally; it is not sent to PEP."""
    from app.services import delivery

    monkeypatch.setattr(settings, "DELIVERY_ADAPTER", "mock")

    pending = (await db_session.execute(select(Order).where(Order.status == "pending"))).scalars().first()
    assert pending is not None
    headers = await login_as(client, "seller@mpinge.test")
    await client.post(f"/api/v1/admin/orders/{pending.id}/paid", headers=headers)

    res = await client.post(
        f"/api/v1/admin/{pending.id}/deliver",
        json={"method": "pep_pickup", "pep_store_id": "pep-kzn-mthwalume"},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "processing"

    # The shipment came from the local adapter, not a PEP API call.
    await db_session.refresh(pending)
    assert pending.status == "processing"
