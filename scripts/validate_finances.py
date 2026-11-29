from decimal import Decimal

from sqlalchemy import select, text

from backend.database import engine
from backend.models import Quote, Payment
from backend.money import money


def validate_finances():

    if engine.dialect.name != "postgresql":
        raise SystemExit("ERROR: Se requiere PostgreSQL.")

    problems = 0
    missing = 0

    with engine.connect() as connection:

        connection.execute(
            text("SET TRANSACTION READ ONLY")
        )

        database = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database != "travel_beyond":
            raise SystemExit("Base de datos incorrecta.")

        quotes = connection.execute(
            select(Quote.__table__)
        ).mappings().all()

        payments = connection.execute(
            select(Payment.__table__)
        ).mappings().all()

        print("\n=== VALIDACION DE COTIZACIONES ===\n")

        for quote in quotes:

            breakdown = quote["breakdown"] or {}
            snapshot = breakdown.get("total")

            if snapshot is None:
                print(
                    f"Cotizacion {quote['id']}: "
                    "Desglose incompleto"
                )
                missing += 1
                continue

            try:
                amount = Decimal(str(snapshot))

                valid = (
                    amount.is_finite()
                    and quote["total"].is_finite()
                    and money(amount) == quote["total"]
                    and quote["total"] >= 0
                )

            except (ArithmeticError, ValueError, TypeError):
                valid = False

            if not valid:
                problems += 1

            print(
                f"Cotizacion {quote['id']}: "
                f"{'OK' if valid else 'REVISAR'}"
            )

        print("\n=== VALIDACION DE PAGOS ===\n")

        quote_map = {
            quote["id"]: quote
            for quote in quotes
        }

        for payment in payments:

            quote = quote_map.get(payment["quote_id"])

            valid = (
                quote is not None
                and quote["status"] == "APPROVED"
                and payment["amount"].is_finite()
                and quote["total"].is_finite()
                and payment["amount"] > 0
                and payment["amount"] <= quote["total"]
            )

            if not valid:
                problems += 1

            print(
                f"Pago {payment['id']}: "
                f"{'OK' if valid else 'REVISAR'}"
            )

        print("\n=== RESUMEN ===\n")
        print("Cotizaciones revisadas:", len(quotes))
        print("Pagos revisados:", len(payments))
        print("Desgloses incompletos:", missing)
        print("Inconsistencias:", problems)

    engine.dispose()

    return problems + missing


if __name__ == "__main__":
    raise SystemExit(
        1 if validate_finances() else 0
    )
