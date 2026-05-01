"""Crea tabelle warehouse: categories, suppliers, items, stock_movements

Revision ID: 0002
Revises: 0001
Create Date: 2025-01-01 10:05:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), nullable=False, autoincrement=True),
        sa.Column("name", sqlmodel.AutoString(length=100), nullable=False),
        sa.Column("description", sqlmodel.AutoString(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_categories_name", "categories", ["name"], unique=True)

    op.create_table(
        "suppliers",
        sa.Column("id", sa.Integer(), nullable=False, autoincrement=True),
        sa.Column("name", sqlmodel.AutoString(length=200), nullable=False),
        sa.Column("contact_email", sqlmodel.AutoString(length=200), nullable=True),
        sa.Column("contact_phone", sqlmodel.AutoString(length=50), nullable=True),
        sa.Column("address", sqlmodel.AutoString(length=500), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_suppliers_name", "suppliers", ["name"], unique=True)

    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), nullable=False, autoincrement=True),
        sa.Column("sku", sqlmodel.AutoString(length=100), nullable=False),
        sa.Column("name", sqlmodel.AutoString(length=300), nullable=False),
        sa.Column("description", sqlmodel.AutoString(length=1000), nullable=True),
        sa.Column("barcode", sqlmodel.AutoString(length=100), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=10, scale=2), server_default="0.00", nullable=False),
        sa.Column("quantity_on_hand", sa.Integer(), server_default="0", nullable=False),
        sa.Column("reorder_point", sa.Integer(), server_default="10", nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("supplier_id", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"]),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_items_sku", "items", ["sku"], unique=True)
    op.create_index("ix_items_name", "items", ["name"])
    op.create_index("ix_items_barcode", "items", ["barcode"], unique=True)

    op.create_table(
        "stock_movements",
        sa.Column("id", sa.Integer(), nullable=False, autoincrement=True),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("movement_type", sqlmodel.AutoString(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("reference_id", sqlmodel.AutoString(length=100), nullable=True),
        sa.Column("notes", sqlmodel.AutoString(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stock_movements_item_id", "stock_movements", ["item_id"])


def downgrade() -> None:
    op.drop_table("stock_movements")
    op.drop_index("ix_items_barcode", table_name="items")
    op.drop_index("ix_items_name", table_name="items")
    op.drop_index("ix_items_sku", table_name="items")
    op.drop_table("items")
    op.drop_index("ix_suppliers_name", table_name="suppliers")
    op.drop_table("suppliers")
    op.drop_index("ix_categories_name", table_name="categories")
    op.drop_table("categories")
