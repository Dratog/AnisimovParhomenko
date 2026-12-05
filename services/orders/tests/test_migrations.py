"""Exercise adoption, expand/contract and preservation of existing data."""

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from orders.config import settings
from orders.migrate import main, migrate
from orders.models import Order


def test_legacy_rows_survive_upgrade_old_writes_and_downgrade(tmp_path):
    url = f"sqlite:///{tmp_path / 'orders.db'}"
    migrate(url, revision="001_orders")
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO orders (account_id,item,quantity) VALUES (1,'legacy',2)")
        )
        # A real pre-Alembic installation has no revision marker.
        connection.execute(text("DELETE FROM alembic_version"))
    assert migrate(url) == (None, "002_note")
    assert migrate(url) == ("002_note", "002_note")
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO orders (account_id,item,quantity) VALUES (1,'old code',1)")
        )
    with Session(engine) as session:
        assert session.get(Order, 1).note is None
        session.add(Order(account_id=1, item="new code", quantity=1, note="keep me"))
        session.commit()
    with pytest.raises(RuntimeError, match="note data loss"):
        migrate(url, "downgrade", "001_orders")
    with engine.begin() as connection:
        assert (
            connection.execute(text("SELECT note FROM orders WHERE item='new code'")).scalar_one()
            == "keep me"
        )
        connection.execute(text("UPDATE orders SET note=NULL"))
    migrate(url, "downgrade", "001_orders")
    assert "note" not in {column["name"] for column in inspect(engine).get_columns("orders")}
    with engine.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM orders")).scalar_one() == 3
    with pytest.raises(RuntimeError, match="nonempty"):
        migrate(url, "downgrade", "base")
    migrate(url)
    engine.dispose()


def test_incompatible_existing_schema_is_rejected(tmp_path):
    url = f"sqlite:///{tmp_path / 'broken.db'}"
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE orders (id INTEGER PRIMARY KEY)"))
    with pytest.raises(RuntimeError, match="incompatible"):
        migrate(url)
    engine.dispose()


def test_cli_upgrade_repeat_and_empty_database_downgrade(tmp_path, monkeypatch, capsys):
    url = f"sqlite:///{tmp_path / 'cli.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    monkeypatch.setattr("sys.argv", ["orders.migrate", "upgrade", "head"])
    main()
    assert "Schema upgraded:" in capsys.readouterr().out
    main()
    assert "Schema unchanged: 002_note" in capsys.readouterr().out
    monkeypatch.setattr("sys.argv", ["orders.migrate", "downgrade", "base"])
    main()
    assert "Schema upgraded:" in capsys.readouterr().out
    engine = create_engine(url)
    assert not inspect(engine).has_table("orders")
    engine.dispose()
    with pytest.raises(ValueError, match="Only upgrade and downgrade"):
        migrate(url, "unsupported")
