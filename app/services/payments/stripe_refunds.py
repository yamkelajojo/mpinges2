"""Real Stripe refunds.

A refund is only ever recorded after the Stripe API call succeeds. If the call
fails the caller gets :class:`RefundError` and no state is written — the
customer is never told they were refunded when no money moved.

Test mode keys are used in development, so these calls are exercised against
Stripe's sandbox in manual verification and mocked in the automated suite.
"""

from __future__ import annotations

import logging
from decimal import Decimal

import stripe
from starlette.concurrency import run_in_threadpool

from app.config import settings

logger = logging.getLogger(__name__)


class RefundError(RuntimeError):
    """Raised when a refund could not be completed at the provider."""


def _to_cents(amount: Decimal) -> int:
    return int(round(float(amount) * 100))


async def _resolve_payment_intent(payment) -> str:
    """Return the Stripe PaymentIntent for a paid payment.

    The intent is captured by the webhook when the order is paid. Older rows
    only carry the Checkout Session id, so fall back to a retrieve.
    """
    intent = getattr(payment, "stripe_payment_intent", None)
    if intent:
        return intent

    session_id = payment.stripe_id
    if not session_id:
        raise RefundError(
            "This payment has no Stripe session or payment intent recorded; "
            "it cannot be refunded through Stripe."
        )
    try:
        session = await run_in_threadpool(stripe.checkout.Session.retrieve, session_id)
    except Exception as exc:  # pragma: no cover - network/provider failure
        raise RefundError(f"Could not look up the Stripe session: {exc}") from exc

    intent = getattr(session, "payment_intent", None)
    if not intent:
        raise RefundError(
            f"Stripe session {session_id} has no payment intent; nothing to refund."
        )
    return intent


async def refund_payment(payment, amount: Decimal | None = None) -> Decimal:
    """Refund ``amount`` (default: the full payment) through Stripe.

    Returns the amount actually refunded. Raises :class:`RefundError` on any
    failure — in which case the caller must not write a refunded state.
    """
    if not settings.STRIPE_SECRET:
        raise RefundError(
            "Stripe is not configured (STRIPE_SECRET is unset), so no refund can be issued."
        )
    if payment.method != "stripe":
        raise RefundError(
            f"Payment {payment.id} was made with {payment.method!r}; only Stripe payments "
            "can be refunded through Stripe."
        )

    amount = Decimal(str(amount if amount is not None else payment.amount))
    if amount <= 0:
        raise RefundError("Refund amount must be positive.")

    already_refunded = Decimal(str(payment.refunded_amount or 0))
    total = Decimal(str(payment.amount))
    if already_refunded + amount > total:
        raise RefundError(
            f"Refund of {amount} exceeds the refundable balance "
            f"({total - already_refunded}) on payment {payment.id}."
        )

    intent = await _resolve_payment_intent(payment)
    cents = _to_cents(amount)

    stripe.api_key = settings.STRIPE_SECRET
    try:
        refund = await run_in_threadpool(
            stripe.Refund.create,
            payment_intent=intent,
            amount=cents,
            metadata={"order_id": str(payment.order_id), "payment_id": str(payment.id)},
        )
    except Exception as exc:  # pragma: no cover - provider failure
        logger.exception("Stripe refund failed for payment %s", payment.id)
        raise RefundError(f"Stripe refund failed: {exc}") from exc

    status = getattr(refund, "status", None)
    if status not in ("succeeded", "pending"):
        raise RefundError(f"Stripe refund did not succeed (status={status!r}).")

    logger.info("Refunded %s on payment %s (stripe %s)", amount, payment.id, getattr(refund, "id", "?"))
    return amount
