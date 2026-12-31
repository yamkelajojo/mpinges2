from datetime import datetime
from sqlalchemy import String, Numeric, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, utcnow


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True, index=True)
    stripe_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    amount: Mapped[float] = mapped_column(Numeric(10, 2))
    refunded_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    currency: Mapped[str] = mapped_column(String(8), default="ZAR")
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)  # pending|paid|refunded|partially_refunded|failed
    # Only two rails exist: "stripe" and "ozow". Enforced by a CHECK constraint
    # in the alembic migration as well as by the Pydantic Literal on CheckoutIn.
    method: Mapped[str] = mapped_column(String(32), default="stripe")
    #: Stripe PaymentIntent, captured by the webhook. Required to issue refunds.
    stripe_payment_intent: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    order = relationship("Order", back_populates="payment")
