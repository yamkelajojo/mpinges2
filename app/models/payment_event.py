from datetime import datetime

from sqlalchemy import String, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, utcnow


class StripeEvent(Base):
    """Durable record of processed Stripe webhook events.

    Stripe retries webhooks, so the same event id can arrive more than once.
    Recording the id before doing any work makes processing idempotent: a
    duplicate is acknowledged and ignored instead of applying the same effect
    twice.
    """

    __tablename__ = "stripe_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    event_type: Mapped[str] = mapped_column(String(128), default="")
    processed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    __table_args__ = (Index("ix_stripe_events_type", "event_type"),)
