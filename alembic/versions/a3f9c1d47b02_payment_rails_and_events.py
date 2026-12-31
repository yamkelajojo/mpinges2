"""Payment rails consolidation: stripe + ozow only.

* adds the payments columns that previously only existed in the ORM
  (reference, phone) plus the Stripe PaymentIntent captured by the webhook
* records processed Stripe webhook events for idempotent handling
* migrates historical payment rows onto the two surviving rails
* enforces the two-rail rule with a CHECK constraint

Revision ID: a3f9c1d47b02
Revises: b0685f1ec22a
Create Date: 2026-12-30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "a3f9c1d47b02"
down_revision = "b0685f1ec22a"
branch_labels = None
depends_on = None


def _existing_columns(table: str) -> set[str]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if table not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def upgrade() -> None:
    # --- payments columns -------------------------------------------------
    # Guarded so the revision is safe on databases created by either
    # `alembic upgrade head` (which lacked these) or by Base.metadata.create_all
    # (which has them). This replaces the runtime PRAGMA-based patching that
    # used to live in app/main.py and only worked on SQLite.
    columns = _existing_columns("payments")
    with op.batch_alter_table("payments", schema=None) as batch_op:
        if "reference" not in columns:
            batch_op.add_column(
                sa.Column("reference", sa.String(length=120), nullable=True)
            )
            batch_op.create_index("ix_payments_reference", ["reference"], unique=False)
        if "phone" not in columns:
            batch_op.add_column(sa.Column("phone", sa.String(length=32), nullable=True))
        if "stripe_payment_intent" not in columns:
            batch_op.add_column(
                sa.Column("stripe_payment_intent", sa.String(length=255), nullable=True)
            )
            batch_op.create_index(
                "ix_payments_stripe_payment_intent", ["stripe_payment_intent"], unique=False
            )

    # --- stripe event log -------------------------------------------------
    op.create_table(
        "stripe_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(length=255), nullable=False),
        sa.Column("event_type", sa.String(length=128), nullable=False),
        sa.Column("processed_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("stripe_events", schema=None) as batch_op:
        batch_op.create_index("ix_stripe_events_event_id", ["event_id"], unique=True)
        batch_op.create_index("ix_stripe_events_type", ["event_type"], unique=False)

    # --- historical payment rows ------------------------------------------
    # M-Pesa never moved money through this application, so those rows were
    # never settled: they become the nearest surviving rail with a terminal
    # state. Sandbox 'mock'/'manual' rows were card simulations, so they map to
    # Stripe with their existing status.
    op.execute("UPDATE payments SET method = 'ozow', status = 'failed' WHERE method = 'm-pesa'")
    op.execute("UPDATE payments SET method = 'stripe' WHERE method IN ('mock', 'manual')")
    op.execute("UPDATE payments SET method = 'stripe' WHERE method IS NULL OR method = ''")

    # --- two-rail constraint ----------------------------------------------
    with op.batch_alter_table("payments", schema=None) as batch_op:
        batch_op.create_check_constraint(
            "ck_payments_method_rails", "method IN ('stripe', 'ozow')"
        )


def downgrade() -> None:
    with op.batch_alter_table("payments", schema=None) as batch_op:
        batch_op.drop_constraint("ck_payments_method_rails", type_="check")

    op.drop_table("stripe_events")

    columns = _existing_columns("payments")
    with op.batch_alter_table("payments", schema=None) as batch_op:
        if "stripe_payment_intent" in columns:
            batch_op.drop_index("ix_payments_stripe_payment_intent")
            batch_op.drop_column("stripe_payment_intent")
        if "phone" in columns:
            batch_op.drop_column("phone")
        if "reference" in columns:
            batch_op.drop_index("ix_payments_reference")
            batch_op.drop_column("reference")
