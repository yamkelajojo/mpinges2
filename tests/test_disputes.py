from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_customer_opens_dispute_supervisor_blocked_seller_resolves(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    # Refunds now move real money at Stripe, so this RBAC test isolates the
    # provider. The provider itself is covered by tests/test_refunds.py.
    async def fake_refund(payment, amount=None):
        return Decimal(str(amount if amount is not None else payment.amount))

    monkeypatch.setattr("app.api.v1.disputes.refund_payment", fake_refund)

    order = (await db_session.execute(select(Order).where(Order.order_number == "MP-2604-8A41F2"))).scalar_one()
    cust_headers = await login_as(client, "customer@mpinge.test")

    opened = await client.post(
        f"/api/v1/orders/{order.id}/disputes",
        headers=cust_headers,
        json={"reason": "Packaging damaged", "note": "Outer box arrived slightly crushed."},
    )
    assert opened.status_code == 201
    dispute_id = opened.json()["id"]
    assert opened.json()["status"] == "open"

    # Supervisor cannot resolve
    sup_headers = await login_as(client, "supervisor@mpinge.test")
    blocked = await client.patch(
        f"/api/v1/disputes/{dispute_id}",
        headers=sup_headers,
        json={"resolution": "refund"},
    )
    assert blocked.status_code == 403

    # Seller resolves with partial refund
    seller_headers = await login_as(client, "seller@mpinge.test")
    resolved = await client.patch(
        f"/api/v1/disputes/{dispute_id}",
        headers=seller_headers,
        json={"resolution": "partial", "refund_amount": 250.0, "resolution_note": "Courtesy credit issued."},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["refund_amount"] == 250.0


@pytest.mark.asyncio
async def test_failed_refund_leaves_the_dispute_unresolved(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    """A refund that the provider refuses must not be recorded as given."""
    from app.services.payments import RefundError

    async def failing_refund(payment, amount=None):
        raise RefundError("Stripe refund failed: card_declined")

    monkeypatch.setattr("app.api.v1.disputes.refund_payment", failing_refund)

    order = (
        await db_session.execute(select(Order).where(Order.order_number == "MP-2604-8A41F2"))
    ).scalar_one()
    cust_headers = await login_as(client, "customer@mpinge.test")
    opened = await client.post(
        f"/api/v1/orders/{order.id}/disputes",
        headers=cust_headers,
        json={"reason": "Wrong item", "note": "Received the wrong colour."},
    )
    assert opened.status_code == 201
    dispute_id = opened.json()["id"]

    seller_headers = await login_as(client, "seller@mpinge.test")
    resolved = await client.patch(
        f"/api/v1/disputes/{dispute_id}",
        headers=seller_headers,
        json={"resolution": "refund"},
    )
    assert resolved.status_code == 502, resolved.text

    from app.models.dispute import Dispute

    dispute = await db_session.get(Dispute, dispute_id)
    assert dispute.status == "open"
    assert dispute.resolution is None
    assert dispute.refund_amount is None
