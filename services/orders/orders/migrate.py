"""Run packaged schema revisions: python -m orders.migrate upgrade head."""

import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine

from orders.config import settings


def migrate(url: str, action: str = "upgrade", revision: str = "head") -> tuple:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            before = MigrationContext.configure(connection).get_current_revision()
            config.attributes["connection"] = connection
            if action == "upgrade":
                command.upgrade(config, revision)
            elif action == "downgrade":
                command.downgrade(config, revision)
            else:
                raise ValueError("Only upgrade and downgrade are supported")
            after = MigrationContext.configure(connection).get_current_revision()
    finally:
        engine.dispose()
    return before, after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["upgrade", "downgrade"])
    parser.add_argument("revision", nargs="?", default="head")
    args = parser.parse_args()
    before, after = migrate(settings.database_url, args.action, args.revision)
    if before == after:
        print(f"Schema unchanged: {after}")
    else:
        print(f"Schema upgraded: {before} -> {after}")


if __name__ == "__main__":
    main()
