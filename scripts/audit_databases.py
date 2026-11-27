
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine, select

from backend.database import Base, engine
import backend.models


def audit_databases():
    if engine.dialect.name != "postgresql":
        raise SystemExit("Se requiere PostgreSQL.")

    source = Path("travel_beyond.db").resolve()

    if not source.is_file():
        raise SystemExit("No se encontro SQLite.")

    sqlite_engine = create_engine(
        "sqlite://",
        creator=lambda: sqlite3.connect(
            source.as_uri() + "?mode=ro",
            uri=True,
        ),
    )

    try:
        with (
            sqlite_engine.connect() as old_db,
            engine.connect() as new_db,
        ):
            for table in Base.metadata.sorted_tables:

                old_rows = {
                    row["id"]: dict(row)
                    for row in old_db.execute(
                        select(table)
                    ).mappings()
                }

                new_rows = {
                    row["id"]: dict(row)
                    for row in new_db.execute(
                        select(table)
                    ).mappings()
                }

                old_ids = set(old_rows)
                new_ids = set(new_rows)

                identical = 0
                different = 0

                print(f"\n=== {table.name.upper()} ===")

                for row_id in sorted(old_ids & new_ids):
                    changed = [
                        column.name
                        for column in table.columns
                        if old_rows[row_id][column.name]
                        != new_rows[row_id][column.name]
                    ]

                    if changed:
                        different += 1
                        print(
                            f"Conflicto ID {row_id}: "
                            f"{', '.join(changed)}"
                        )
                    else:
                        identical += 1

                print("Identicos:", identical)
                print("Diferentes:", different)
                print("Solo SQLite:", sorted(old_ids - new_ids))
                print("Solo PostgreSQL:", sorted(new_ids - old_ids))

    finally:
        sqlite_engine.dispose()
        engine.dispose()


if __name__ == "__main__":
    audit_databases()
