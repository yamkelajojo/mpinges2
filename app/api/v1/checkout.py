"""Checkout: exactly two payment rails, Stripe (card) and Ozow (instant EFT).

Removed rails are rejected by the Pydantic ``Literal`` on ``CheckoutIn``
before this router runs, so there is no legacy acceptance path here. The only
remaining simulation is the automatic sandbox fallback, and it is unreachable
outside a sandbox environment.
"""

import logging
from decimal import Decimal

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_optional_user, read_session_id
from app.api.v1.cart import resolve_cart
from app.config import settings
from app.database import get_db
from app.models.order import Order
from app.models.payment import Payment
from app.data.pep_stores import validate_store_id
from app.models.user import User
from app.schemas import CheckoutIn
from app.services.order_service import OrderService
from app.services.payments import (
    OzowUnavailable,
    resolve_ozow_provider,
)

router = APIRouter(prefix="/checkout", tags=["checkout"])
logger = logging.getLogger(__name__)


async def _payment_for_order(db: AsyncSession, order_id: int) -> Payment | None:
    res = await db.execute(select(Payment).where(Payment.order_id == order_id))
    return res.scalar_one_or_none()


def _order_response(order: Order, **extra) -> dict:
    payload = {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "total": float(order.total),
    }
    payload.update(extra)
    return payload


@router.post("")
async def checkout(
    payload: CheckoutIn,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    sid = read_session_id(request)
    cart = await resolve_cart(db, user, sid, create=False)

    # The schema guarantees "stripe" | "ozow"; an omitted method defaults to
    # the primary rail, never to a simulation.
    payment_method = (payload.payment_method or "stripe").lower()

    # A pickup destination must be one of the vetted PEP PAXI stores. The name
    # and coordinates are taken from that list, so the client cannot invent a
    # place to ship to.
    pep_store_id = payload.pep_store_id
    pep_store_name = payload.pep_store_name
    pep_store_lat = payload.pep_store_lat
    pep_store_lng = payload.pep_store_lng
    if pep_store_id:
        store = validate_store_id(pep_store_id)
        pep_store_name = store["name"]
        pep_store_lat = store["lat"]
        pep_store_lng = store["lng"]

    order = await OrderService.create_order_from_cart(
        db,
        cart,
        user,
        address_id=payload.address_id,
        new_address=payload.address.model_dump() if payload.address else None,
        guest_email=str(payload.guest_email) if payload.guest_email else None,
        guest_name=payload.guest_name,
        guest_phone=payload.phone or payload.guest_phone,
        notes=payload.notes,
        delivery_adapter=payload.delivery_adapter,
        pep_store_id=pep_store_id,
        pep_store_name=pep_store_name,
        pep_store_address=payload.pep_store_address,
        pep_store_lat=pep_store_lat,
        pep_store_lng=pep_store_lng,
        payment_method=payment_method,
    )

    if payment_method == "stripe":
        return await _checkout_stripe(db, order)

    return await _checkout_ozow(db, order)


async def _checkout_stripe(db: AsyncSession, order: Order) -> dict:
    if not settings.STRIPE_SECRET:
        # No keys: either the sandbox simulation (local/test) or a hard stop.
        if settings.is_sandbox:
            logger.info(
                "Stripe is not configured; order %s left pending for sandbox simulation",
                order.order_number,
            )
            return _order_response(
                order,
                checkout_url=f"/account/orders/{order.id}?pending=1",
                mode="sandbox",
                warning=(
                    "Stripe is not configured in this sandbox, so the order is saved as "
                    "pending. Use the sandbox payment simulation or let the seller mark it paid."
                ),
            )
        raise HTTPException(
            status_code=503,
            detail=(
                "Card payments are unavailable: STRIPE_SECRET is not configured. "
                "Set it before accepting orders in this environment."
            ),
        )

    stripe.api_key = settings.STRIPE_SECRET
    try:
        session = await run_in_threadpool(
            stripe.checkout.Session.create,
            payment_method_types=["card"],
            line_items=[
                {
                    "price_data": {
                        "currency": "zar",
                        "product_data": {"name": f"Mpinge's Order {order.order_number}"},
                        "unit_amount": int(round(float(order.total) * 100)),
                    },
                    "quantity": 1,
                }
            ],
            mode="payment",
            success_url=f"{settings.APP_URL}/account/orders/{order.id}?paid=1",
            cancel_url=f"{settings.APP_URL}/cart",
            metadata={"order_id": str(order.id)},
        )
    except Exception:
        logger.exception("Stripe Checkout Session creation failed for order %s", order.id)
        if settings.is_sandbox:
            return _order_response(
                order,
                checkout_url=f"/account/orders/{order.id}?pending=1",
                mode="sandbox",
                warning=(
                    "The payment provider is temporarily unavailable; the order was saved "
                    "for manual reconciliation."
                ),
            )
        raise HTTPException(
            status_code=502,
            detail="The card payment provider is temporarily unavailable. Please retry.",
        )

    payment = await _payment_for_order(db, order.id)
    if payment:
        payment.stripe_id = session.id
        payment.method = "stripe"
        await db.commit()

    return _order_response(order, checkout_url=session.url, mode="stripe")


async def _checkout_ozow(db: AsyncSession, order: Order) -> dict:
    try:
        provider = resolve_ozow_provider()
    except OzowUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    reference = f"OZOW-{order.order_number}"
    amount = Decimal(str(order.total))
    return_url = f"{settings.APP_URL}/account/orders/{order.id}?paid=1"

    try:
        checkout = await provider.create_checkout(
            reference=reference,
            amount=amount,
            return_url=return_url,
        )
    except NotImplementedError as exc:
        # The live adapter is a documented stub: surface it rather than
        # silently falling back to the simulation.
        logger.error("Live Ozow adapter is not implemented: %s", exc)
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except OzowUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    payment = await _payment_for_order(db, order.id)
    if payment:
        payment.reference = checkout.reference
        payment.method = "ozow"
        await db.commit()

    return _order_response(
        order,
        checkout_url=checkout.checkout_url,
        mode=checkout.mode,
        reference=checkout.reference,
        message=checkout.message,
    )


async def _resolve_ozow_order(db: AsyncSession, reference: str) -> Order:
    res = await db.execute(select(Payment).where(Payment.reference == reference))
    payment = res.scalar_one_or_none()
    if payment is None:
        raise HTTPException(status_code=404, detail="Unknown Ozow payment reference.")
    res = await db.execute(select(Order).where(Order.id == payment.order_id))
    order = res.scalar_one_or_none()
    if order is None:
        raise HTTPException(status_code=404, detail="Unknown Ozow payment reference.")
    return order


def _assert_order_access(order: Order, user: User | None) -> None:
    """A signed-in caller must own the order; guests may only touch guest orders."""
    if user is None:
        if order.customer_id is not None:
            raise HTTPException(status_code=403, detail="Forbidden")
        return
    if order.customer_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")


@router.post("/ozow/{reference}/complete")
async def complete_ozow(
    reference: str,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """Receive -> verify -> only then mutate order state.

    The verification step is delegated to the active Ozow provider so that the
    live implementation can add hash verification without the router changing.
    """
    order = await _resolve_ozow_order(db, reference)
    _assert_order_access(order, user)

    try:
        provider = resolve_ozow_provider()
    except OzowUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        payload = await request.json()
    except Exception:
        payload = {}
    if not isinstance(payload, dict):
        payload = {"reference": reference, "status": "success"}

    try:
        verification = await provider.verify_return(payload)
    except NotImplementedError as exc:
        logger.error("Live Ozow adapter is not implemented: %s", exc)
        raise HTTPException(status_code=501, detail=str(exc)) from exc

    if not verification.verified:
        raise HTTPException(status_code=400, detail=verification.message or "Ozow return rejected.")

    payment = await _payment_for_order(db, order.id)
    if payment is None or payment.method != "ozow":
        raise HTTPException(status_code=404, detail="Unknown Ozow payment reference.")
    if verification.amount is not None:
        expected = Decimal(str(order.total))
        if Decimal(str(verification.amount)).quantize(Decimal("0.01")) != expected.quantize(
            Decimal("0.01")
        ):
            raise HTTPException(
                status_code=400,
                detail="Ozow return amount does not match the order total.",
            )

    updated = await OrderService.mark_paid(
        db, order.id, stripe_id=None, method="ozow"
    )
    return {
        "order_id": updated.id,
        "order_number": updated.order_number,
        "status": updated.status,
        "mode": provider.name,
    }


@router.post("/ozow/{reference}/cancel")
async def cancel_ozow(
    reference: str,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """The buyer abandoned the hosted redirect.

    The order stays pending (it is still payable); nothing is marked paid and
    nothing is cancelled, because the buyer may simply return.
    """
    order = await _resolve_ozow_order(db, reference)
    _assert_order_access(order, user)
    return {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status,
    }


@router.post("/mock-pay/{order_id}")
async def mock_pay(
    order_id: int,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """Sandbox payment simulation.

    Reachable only in a sandbox environment with Stripe unconfigured. It is not
    a payment method: it cannot be selected at checkout, and it does not exist
    outside local/test.
    """
    if not settings.is_sandbox:
        raise HTTPException(status_code=403, detail="Sandbox payment is disabled in this environment.")
    if settings.STRIPE_SECRET:
        raise HTTPException(
            status_code=403, detail="Mock payment disabled when live Stripe is configured."
        )
    res = await db.execute(select(Order).where(Order.id == order_id))
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if not user or order.customer_id is None or order.customer_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    updated = await OrderService.mark_paid(
        db, order_id, stripe_id=f"mock_cs_{order.order_number}", method="stripe"
    )
    return {"ok": True, "order_id": updated.id, "status": updated.status}
