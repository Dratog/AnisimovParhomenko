"""Use the application engine without credentials in an alembic.ini."""

from alembic import context

from orders.db import Base
from orders.models import Order  # noqa: F401

connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
with context.begin_transaction():
    context.run_migrations()
