"""Create an empty DB or adopt the existing compatible orders table."""

import sqlalchemy as sa
from alembic import op

revision = "001_orders"
down_revision = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("orders"):
        expected = {"id", "account_id", "item", "quantity", "created_at"}
        if not expected.issubset({column["name"] for column in inspector.get_columns("orders")}):
            raise RuntimeError("Existing orders table is incompatible; restore or inspect backup")
        return
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("item", sa.String(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )


def downgrade():
    if op.get_bind().execute(sa.text("SELECT COUNT(*) FROM orders")).scalar_one():
        raise RuntimeError("Refusing to delete nonempty orders table; preserve data first")
    op.drop_table("orders")
