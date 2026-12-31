"""Cart uniqueness constraints and slug collision handling.

Revision ID: d5b1f0a83c47
Revises: c4e8a2f71d93
Create Date: 2026-12-30

Adds:
* UNIQUE (cart_items.cart_id, cart_items.product_variant_id)
* UNIQUE (carts.session_id)

Both are backed by a data step that collapses the duplicates a database can
already contain, because adding the constraint would otherwise fail.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "d5b1f0a83c47"
down_revision = "c4e8a2f71d93"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    return name in sa.inspect(op.get_bind()).get_table_names()


def _index_names(table: str) -> set[str]:
    if not _has_table(table):
        return set()
    return {i["name"] for i in sa.inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    if _has_table("cart_items"):
        # Collapse duplicate lines first: keep the oldest row and add the newer
        # quantities to it. Doing this before the constraint means the migration
        # can run on a database that already has duplicates.
        op.execute(
            """
            UPDATE cart_items
               SET quantity = quantity + (
                   SELECT COALESCE(SUM(ci.quantity), 0)
                     FROM cart_items ci
                    WHERE ci.cart_id = cart_items.cart_id
                      AND ci.product_variant_id = cart_items.product_variant_id
                      AND ci.id <> cart_items.id
               )
             WHERE id IN (
                   SELECT MIN(id) FROM cart_items GROUP BY cart_id, product_variant_id
             )
            """
        )
        op.execute(
            """
            DELETE FROM cart_items
             WHERE id NOT IN (
                   SELECT MIN(id) FROM cart_items GROUP BY cart_id, product_variant_id
             )
            """
        )

        indexes = _index_names("cart_items")
        if "uq_cart_items_cart_variant" not in indexes:
            # A unique index, not a table constraint: SQLite cannot ALTER TABLE
            # to add a constraint, and an index enforces the same rule.
            op.create_index(
                "uq_cart_items_cart_variant", "cart_items", ["cart_id", "product_variant_id"], unique=True
            )

    if _has_table("carts"):
        # A session should own exactly one guest cart. Move the duplicate carts'
        # items onto the oldest cart, then drop the duplicates.
        op.execute(
            """
            UPDATE cart_items
               SET cart_id = (
                   SELECT MIN(c2.id) FROM carts c2
                    WHERE c2.session_id = (
                        SELECT session_id FROM carts WHERE id = cart_items.cart_id
                    )
               )
             WHERE cart_id IN (
                   SELECT id FROM carts
                    WHERE session_id IS NOT NULL
                      AND id NOT IN (
                          SELECT MIN(id) FROM carts
                           WHERE session_id IS NOT NULL
                           GROUP BY session_id
                      )
             )
            """
        )
        op.execute(
            """
            DELETE FROM carts
             WHERE session_id IS NOT NULL
               AND id NOT IN (
                   SELECT MIN(id) FROM carts WHERE session_id IS NOT NULL GROUP BY session_id
               )
            """
        )
        indexes = _index_names("carts")
        if "uq_carts_session_id" not in indexes:
            op.create_index("uq_carts_session_id", "carts", ["session_id"], unique=True)


def downgrade() -> None:
    if _has_table("cart_items") and "uq_cart_items_cart_variant" in _index_names("cart_items"):
        op.drop_index("uq_cart_items_cart_variant", table_name="cart_items")
    if _has_table("carts") and "uq_carts_session_id" in _index_names("carts"):
        op.drop_index("uq_carts_session_id", table_name="carts")
