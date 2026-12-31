"""Refunds move real money at Stripe.

Every external call is mocked: no test here touches the Stripe network.
"""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models.order import Order
from app.services.payments import RefundError, refund_payment


def _payment(**overrides):
    base = dict(
        id=1,
        order_id=1,
        amount=250.0,
        refunded_amount=0.0,
        method="stripe",
        stripe_id="cs_test_123",
        stripe_payment_intent="pi_test_123",
    )
    base.update(overrides)
    return SimpleNamespace(**base)


class _FakeRefund:
    def __init__(self, status="succeeded"):
        self.status = status
        self.id = "re_test_1"


@pytest.fixture
def stripe_configured(monkeypatch):
    monkeypatch.setattr(settings, "STRIPE_SECRET", "sk_test_dummy")


@pytest.mark.asyncio
async def test_refund_payment_calls_stripe_with_cents(monkeypatch, stripe_configured):
    calls: list[dict] = []

    def fake_create(**kwargs):
        calls.append(kwargs)
        return _FakeRefund()

    monkeypatch.setattr("app.services.payments.stripe_refunds.stripe.Refund.create", fake_create)

    refunded = await refund_payment(_payment())

    assert refunded == Decimal("250.00")
    assert len(calls) == 1
    assert calls[0]["payment_intent"] == "pi_test_123"
    assert calls[0]["amount"] == 25000  # cents, not rands
    assert calls[0]["metadata"]["order_id"] == "1"


@pytest.mark.asyncio
async def test_partial_refund_uses_the_requested_amount(monkeypatch, stripe_configured):
    calls: list[dict] = []

    def fake_create(**kwargs):
        calls.append(kwargs)
        return _FakeRefund()

    monkeypatch.setattr("app.services.payments.stripe_refunds.stripe.Refund.create", fake_create)

    refunded = await refund_payment(_payment(), amount=Decimal("37.50"))
    assert refunded == Decimal("37.50")
    assert calls[0]["amount"] == 3750


@pytest.mark.asyncio
async def test_refund_rejected_when_stripe_is_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "STRIPE_SECRET", "")
    with pytest.raises(RefundError, match="not configured"):
        await refund_payment(_payment())


@pytest.mark.asyncio
async def test_refund_rejected_for_a_non_stripe_payment(monkeypatch, stripe_configured):
    with pytest.raises(RefundError, match="only Stripe payments"):
        await refund_payment(_payment(method="ozow"))


@pytest.mark.asyncio
async def test_refund_rejected_when_it_exceeds_the_balance(monkeypatch, stripe_configured):
    with pytest.raises(RefundError, match="exceeds the refundable balance"):
        await refund_payment(_payment(refunded_amount=200.0), amount=Decimal("100"))


@pytest.mark.asyncio
async def test_refund_failure_is_raised_not_swallowed(monkeypatch, stripe_configured):
    def boom(**_kwargs):
        raise RuntimeError("card_declined")

    monkeypatch.setattr("app.services.payments.stripe_refunds.stripe.Refund.create", boom)
    with pytest.raises(RefundError, match="Stripe refund failed"):
        await refund_payment(_payment())


@pytest.mark.asyncio
async def test_failed_refund_leaves_the_payment_untouched(
    client: AsyncClient, db_session: AsyncSession, monkeypatch, stripe_configured
):
    """The API path: a provider failure must not write a refunded state."""
    order = (
        await db_session.execute(
            select(Order)
            .options(selectinload(Order.payment))
            .where(Order.order_number == "MP-2604-8A41F2")
        )
    ).scalar_one()
    payment_before = (order.payment.status, order.payment.refunded_amount)

    def boom(**_kwargs):
        raise RuntimeError("card_declined")

    monkeypatch.setattr("app.services.payments.stripe_refunds.stripe.Refund.create", boom)

    from tests.conftest import login_as

    customer_headers = await login_as(client, "customer@mpinge.test")
    seller_headers = await login_as(client, "seller@mpinge.test")
    dispute_id = await _open_dispute(client, db_session, order, customer_headers)
    res = await client.patch(
        f"/api/v1/disputes/{dispute_id}",
        headers=seller_headers,
        json={"resolution": "refund"},
    )
    assert res.status_code == 502, res.text

    await db_session.refresh(order.payment)
    assert (order.payment.status, order.payment.refunded_amount) == payment_before


async def _open_dispute(client, db_session, order, headers) -> int:
    """Open a dispute as the order's customer (only the customer may)."""
    res = await client.post(
        f"/api/v1/orders/{order.id}/disputes",
        headers=headers,
        json={"reason": "Damaged", "note": "Box crushed."},
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


@pytest.mark.asyncio
async def test_cancelling_a_paid_order_refunds_it(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Cancelling a paid order must give the money back, not just flip a status."""
    order = (
        await db_session.execute(
            select(Order)
            .options(selectinload(Order.payment))
            .where(Order.order_number == "MP-2604-9D02E7")
        )
    ).scalar_one()
    assert order.status == "paid"

    calls: list[object] = []

    async def fake_refund(payment, amount=None):
        calls.append(payment)
        return Decimal(str(payment.amount))

    monkeypatch.setattr("app.api.v1.orders.refund_payment", fake_refund)

    from tests.conftest import login_as

    headers = await login_as(client, "customer@mpinge.test")
    res = await client.post(f"/api/v1/orders/{order.id}/cancel", headers=headers)
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "cancelled"

    assert len(calls) == 1
    await db_session.refresh(order.payment)
    assert order.payment.status == "refunded"
    assert order.payment.refunded_amount == order.payment.amount
