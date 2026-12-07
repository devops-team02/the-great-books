"""added nullable=false

Revision ID: bc6c873eb436
Revises: fb04b09aaf4a
Create Date: 2026-12-02 17:43:14.765268

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bc6c873eb436'
down_revision = 'fb04b09aaf4a'
branch_labels = ('house_owner_feature',)
depends_on = None


def upgrade():
    with op.batch_alter_table("houses", schema=None) as batch_op:
        batch_op.add_column(sa.Column("owner_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("approved", sa.Boolean(), nullable=True))
        batch_op.create_foreign_key(
            "fk_houses_owner_id_users", "users", ["owner_id"], ["id"]
        )

    op.execute(
        sa.text(
            """
            UPDATE houses
            SET owner_id = (
                SELECT MIN(users.id)
                FROM users
                JOIN roles ON roles.id = users.role_id
                WHERE users.house_id = houses.id
                  AND lower(roles.role_name) = 'noble'
            )
            WHERE owner_id IS NULL
            """
        )
    )
    ownerless_houses = op.get_bind().execute(
        sa.text("SELECT count(*) FROM houses WHERE owner_id IS NULL")
    ).scalar()
    if ownerless_houses:
        raise RuntimeError(
            f"Cannot assign owners to {ownerless_houses} existing houses; "
            "assign a lord to each house and retry the migration"
        )

    op.execute(
        sa.text("UPDATE houses SET approved = false WHERE approved IS NULL")
    )
    with op.batch_alter_table("houses", schema=None) as batch_op:
        batch_op.alter_column(
            "owner_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
        batch_op.alter_column(
            "approved",
            existing_type=sa.Boolean(),
            nullable=False,
        )


def downgrade():
    with op.batch_alter_table("houses", schema=None) as batch_op:
        batch_op.drop_constraint(
            "fk_houses_owner_id_users", type_="foreignkey"
        )
        batch_op.drop_column("approved")
        batch_op.drop_column("owner_id")
