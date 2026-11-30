from sqlalchemy import inspect, text

from .database import Base, engine
from . import models as _models  # Register every mapped table before create_all.

from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory

_SQLITE_ADDITIONS = {
    "tours": {
        "is_active": "BOOLEAN NOT NULL DEFAULT 1",
        "translations": "JSON NOT NULL DEFAULT '{}'",
    },
    "customers": {
        "first_name": "VARCHAR(100) NOT NULL DEFAULT ''",
        "last_name": "VARCHAR(100) NOT NULL DEFAULT ''",
        "origin": "VARCHAR(150) NOT NULL DEFAULT ''",
    },
    "travel_requests": {
        "travel_period": "VARCHAR(160) NOT NULL DEFAULT 'Fecha histórica'",
        "destinations": "JSON NOT NULL DEFAULT '[]'",
        "travel_motives": "JSON NOT NULL DEFAULT '[]'",
        "duration_days": "INTEGER NOT NULL DEFAULT 1",
        "include_accommodation": "BOOLEAN NOT NULL DEFAULT 0",
        "accommodation_preferences": "TEXT NOT NULL DEFAULT ''",
        "language": "VARCHAR(20) NOT NULL DEFAULT 'en'",
        "consent": "BOOLEAN NOT NULL DEFAULT 0",
        "consent_at": "DATETIME",
        "consent_version": "VARCHAR(64)",
        "pipedrive_person_id": "INTEGER",
        "integration_sync_status": "VARCHAR(32) NOT NULL DEFAULT 'pending'",
        "integration_sync_error": "TEXT",
    },
    "tariff_cards": {
        "rate_unit": "VARCHAR(40) NOT NULL DEFAULT 'traveler_day'",
    },
    "quotes": {
        "tariff_id": "INTEGER REFERENCES tariff_cards(id)",
        "breakdown": "JSON NOT NULL DEFAULT '{}'",
        "rule_version": "VARCHAR(40) NOT NULL DEFAULT 'legacy'",
        "is_demo": "BOOLEAN NOT NULL DEFAULT 1",
        "rejected_by": "VARCHAR(150)",
        "rejected_at": "DATETIME",
        "rejection_reason": "TEXT",
        "pipedrive_deal_id": "INTEGER",
    },
    "payments": {
        "external_transaction_id": "VARCHAR(200)",
    },
}


def migrate_database() -> None:
    if engine.dialect.name == "postgresql":
        project_root = Path(__file__).resolve().parents[1]

        config = Config(str(project_root / "alembic.ini"))
        config.set_main_option(
            "script_location",
            str(project_root / "migrations"),
        )

        scripts = ScriptDirectory.from_config(config)

        with engine.connect() as connection:
            migration_context = MigrationContext.configure(connection)

            current_heads = set(
                migration_context.get_current_heads()
            )
            expected_heads = set(scripts.get_heads())

        if not expected_heads or current_heads != expected_heads:
            raise RuntimeError(
                "La base PostgreSQL no está actualizada. "
                "Ejecuta alembic upgrade head."
            )

        return

    if engine.dialect.name != "sqlite":
        raise RuntimeError(
            "Motor de base de datos no compatible."
        )
    Base.metadata.create_all(bind=engine)

    with engine.begin() as connection:
        for table_name, columns in _SQLITE_ADDITIONS.items():
            existing_columns = {
                column["name"] for column in inspect(connection).get_columns(table_name)
            }
            for column_name, definition in columns.items():
                if column_name not in existing_columns:
                    connection.execute(
                        text(
                            f'ALTER TABLE "{table_name}" '
                            f'ADD COLUMN "{column_name}" {definition}'
                        )
                    )

        connection.execute(
            text(
                "UPDATE travel_requests "
                "SET language = COALESCE(("
                "SELECT customers.language FROM customers "
                "WHERE customers.id = travel_requests.customer_id"
                "), 'en')"
            )
        )
        connection.execute(
            text(
                "UPDATE travel_requests "
                "SET destinations = json_array(destination) "
                "WHERE destinations = '[]' OR destinations IS NULL"
            )
        )
        connection.execute(
            text(
                "UPDATE travel_requests "
                "SET travel_motives = json_array(travel_style) "
                "WHERE travel_motives = '[]' OR travel_motives IS NULL"
            )
        )
        connection.execute(
            text(
                "UPDATE customers SET origin = country "
                "WHERE (origin = '' OR origin IS NULL) AND country IS NOT NULL"
            )
        )

        duplicate_payment = connection.execute(
            text(
                "SELECT quote_id FROM payments "
                "GROUP BY quote_id HAVING COUNT(*) > 1 LIMIT 1"
            )
        ).first()
        if duplicate_payment:
            raise RuntimeError(
                "Hay más de un pago para una cotización en SQLite; "
                f"revisa quote_id={duplicate_payment[0]} antes de migrar."
            )

        connection.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_payments_quote_id "
                "ON payments (quote_id)"
            )
        )
        connection.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "uq_payments_external_transaction_id "
                "ON payments (external_transaction_id) "
                "WHERE external_transaction_id IS NOT NULL"
            )
        )
