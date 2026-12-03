"""add gold and knight equipment

Revision ID: 37ea31eb0965
Revises: fb04b09aaf4a
Create Date: 2026-12-03 14:55:19.771766

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "37ea31eb0965"
down_revision = "fb04b09aaf4a"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "shop_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_key", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("base_price", sa.Integer(), nullable=False),
        sa.Column("upgrade_cost", sa.Integer(), nullable=False),
        sa.Column("stat_field", sa.String(length=20), nullable=False),
        sa.Column("stat_bonus", sa.Integer(), nullable=False),
        sa.CheckConstraint("base_price > 0", name="check_shop_base_price"),
        sa.CheckConstraint("stat_bonus > 0", name="check_shop_stat_bonus"),
        sa.CheckConstraint("upgrade_cost > 0", name="check_shop_upgrade_cost"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("item_key"),
    )
    op.create_table(
        "knight_equipment",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("item_key", sa.String(length=50), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("tier", sa.Integer(), nullable=False),
        sa.Column("is_equipped", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "tier >= 1 AND tier <= 3", name="check_equipment_tier"
        ),
        sa.ForeignKeyConstraint(["item_key"], ["shop_items.item_key"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "item_key", name="uq_user_equipment_item"
        ),
    )
    with op.batch_alter_table("stats", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "gold",
                sa.Integer(),
                server_default=sa.text("500"),
                nullable=False,
            )
        )
        batch_op.create_check_constraint("check_gold", "gold >= 0")


def downgrade():
    with op.batch_alter_table("stats", schema=None) as batch_op:
        batch_op.drop_constraint("check_gold", type_="check")
        batch_op.drop_column("gold")

    op.drop_table("knight_equipment")
    op.drop_table("shop_items")
