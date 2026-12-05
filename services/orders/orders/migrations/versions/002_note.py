"""Expand schema with a nullable field; old INSERT and SELECT remain valid."""

import sqlalchemy as sa
from alembic import op

revision = "002_note"
down_revision = "001_orders"


def upgrade():
    op.add_column("orders", sa.Column("note", sa.String(), nullable=True))


def downgrade():
    populated = (
        op.get_bind()
        .execute(sa.text("SELECT COUNT(*) FROM orders WHERE note IS NOT NULL"))
        .scalar_one()
    )
    if populated:
        raise RuntimeError("Refusing note data loss; export notes and clear them explicitly first")
    with op.batch_alter_table("orders") as batch:
        batch.drop_column("note")
