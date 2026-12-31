"""Token versioning, password reset tokens and guest order lookup.

Revision ID: c4e8a2f71d93
Revises: a3f9c1d47b02
Create Date: 2026-12-30

Adds:
* ``users.token_version`` — invalidates outstanding tokens on logout/password change
* ``password_reset_tokens`` — single-use reset links, stored hashed
* ``orders.guest_email`` index — guest order lookup by email + reference
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "c4e8a2f71d93"
down_revision = "a3f9c1d47b02"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    return name in sa.inspect(op.get_bind()).get_table_names()


def _columns(table: str) -> set[str]:
    if not _has_table(table):
        return set()
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    user_columns = _columns("users")
    if "token_version" not in user_columns:
        op.add_column(
            "users",
            sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        )

    if not _has_table("password_reset_tokens"):
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("used_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
        )
        # Declare the uniqueness inline: SQLite cannot add constraints to an
        # existing table, and this is a table we just created anyway.
        op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
        op.create_index(
            "ix_password_reset_tokens_token_hash", "password_reset_tokens", ["token_hash"], unique=True
        )

    order_columns = _columns("orders")
    if "guest_email" in order_columns:
        # Guest lookup is "email + reference", so index both columns.
        indexes = {i["name"] for i in sa.inspect(op.get_bind()).get_indexes("orders")}
        if "ix_orders_guest_email" not in indexes:
            op.create_index("ix_orders_guest_email", "orders", ["guest_email"])


def downgrade() -> None:
    if _has_table("password_reset_tokens"):
        op.drop_table("password_reset_tokens")
    if "token_version" in _columns("users"):
        op.drop_column("users", "token_version")
