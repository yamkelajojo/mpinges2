from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import OWNER_ROLES, STAFF_ROLES, get_current_user, require_roles
from app.database import get_db
from app.models.dispute import Dispute
from app.models.order import Order
from app.models.user import User
from app.schemas import DisputeIn, DisputeOut, DisputeResolveIn
from app.services.payments import RefundError, refund_payment
from app.services.order_service import OrderService

router = APIRouter(tags=["disputes"])


@router.get("/disputes", response_model=list[DisputeOut])
async def list_disputes(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Dispute).order_by(Dispute.created_at.desc(), Dispute.id.desc())
    if user.role not in STAFF_ROLES:
        stmt = stmt.where(Dispute.customer_id == user.id)
    res = await db.execute(stmt)
    return [DisputeOut.model_validate(d) for d in res.scalars().all()]


@router.post("/orders/{order_id}/disputes", response_model=DisputeOut, status_code=201)
async def open_dispute(
    order_id: int,
    payload: DisputeIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ores = await db.execute(select(Order).where(Order.id == order_id))
    order = ores.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if order.customer_id != user.id:
        raise HTTPException(status_code=403, detail="Only the order customer can open a dispute.")

    existing = await db.execute(
        select(Dispute.id)
        .where(Dispute.order_id == order.id, Dispute.status != "resolved")
        .limit(1)
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="This order already has an open dispute.")

    dispute = Dispute(
        order_id=order.id,
        customer_id=user.id,
        reason=payload.reason.strip(),
        note=payload.note.strip() if payload.note else None,
        status="open",
    )
    db.add(dispute)
    await OrderService.notify_order_status(
        db,
        order,
        title=f"Dispute opened — {order.order_number}",
        body=f"We received your dispute regarding '{dispute.reason}'. Our atelier owner will review it shortly.",
        notif_type="dispute",
    )
    await db.commit()
    await db.refresh(dispute)
    return DisputeOut.model_validate(dispute)


@router.patch("/disputes/{dispute_id}", response_model=DisputeOut)
async def resolve_dispute(
    dispute_id: int,
    payload: DisputeResolveIn,
    user: User = Depends(require_roles(*OWNER_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Dispute)
        .options(selectinload(Dispute.order).selectinload(Order.payment))
        .where(Dispute.id == dispute_id)
    )
    dispute = res.scalar_one_or_none()
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found.")

    if payload.resolution:
        # Money moves first, and only then does the dispute change state. A
        # failed refund therefore leaves the dispute untouched rather than
        # half-resolved, and a customer is never told they were refunded when
        # no money moved.
        payment = dispute.order.payment if dispute.order else None
        refunded: float | None = None
        if payment is not None and payload.resolution in ("refund", "partial"):
            requested = (
                payment.amount if payload.resolution == "refund" else payload.refund_amount or 0
            )
            try:
                refunded = float(
                    await refund_payment(payment, Decimal(str(requested)))
                )
            except RefundError as exc:
                raise HTTPException(status_code=502, detail=str(exc)) from exc

        dispute.resolution = payload.resolution
        dispute.status = "resolved"
        dispute.resolved_by_id = user.id
        if refunded is not None and payment is not None:
            dispute.refund_amount = refunded
            payment.refunded_amount = float(payment.refunded_amount or 0) + refunded
            payment.status = (
                "refunded"
                if payment.refunded_amount >= float(payment.amount)
                else "partially_refunded"
            )
    elif payload.status:
        # A status-only update. Deliberately an elif: a resolution always wins,
        # and it must not pre-set the status before the refund has succeeded.
        dispute.status = payload.status
    if payload.resolution_note is not None:
        dispute.resolution_note = payload.resolution_note

    if dispute.order:
        await OrderService.notify_order_status(
            db,
            dispute.order,
            title=f"Dispute updated — {dispute.order.order_number}",
            body=f"Your dispute is now '{dispute.status}'"
            + (f" ({dispute.resolution})." if dispute.resolution else "."),
            notif_type="dispute",
        )

    await db.commit()
    await db.refresh(dispute)
    return DisputeOut.model_validate(dispute)
