from sqlalchemy import text

from backend.database import engine, Base
import backend.models


def validate_postgresql():

    if engine.dialect.name != "postgresql":
        raise SystemExit("ERROR: Se requiere PostgreSQL.")

    problems = 0

    with engine.connect() as connection:

        database = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database != "travel_beyond":
            raise SystemExit("ERROR: Base de datos incorrecta.")

        print("Base de datos:", database)
        print("\n=== VALIDACION DE SECUENCIAS ===\n")

        for table in Base.metadata.sorted_tables:

            name = table.name

            sequence = connection.execute(
                text("""
                    SELECT pg_get_serial_sequence(
                        :table_name, 'id'
                    )
                """),
                {"table_name": f"public.{name}"},
            ).scalar()

            if not sequence:
                print(f"{name}: secuencia no encontrada")
                problems += 1
                continue

            max_id = connection.execute(
                text(
                    f'SELECT COALESCE(MAX(id), 0) '
                    f'FROM public."{name}"'
                )
            ).scalar_one()

            last_value, is_called = connection.execute(
                text(
                    f"SELECT last_value, is_called "
                    f"FROM {sequence}"
                )
            ).one()

            increment, cache, cycle = connection.execute(
                text("""
                    SELECT seqincrement, seqcache, seqcycle
                    FROM pg_sequence
                    WHERE seqrelid = CAST(:sequence AS regclass)
                """),
                {"sequence": sequence},
            ).one()

            if increment != 1 or cache != 1 or cycle:
                print(f"{name}: configuracion no estandar")
                problems += 1
                continue

            next_id = (
                last_value + increment
                if is_called
                else last_value
            )

            valid = next_id > max_id

            if not valid:
                problems += 1

            status = "OK" if valid else "REVISAR"

            print(
                f"{name:25} "
                f"max_id={max_id:<5} "
                f"next_id={next_id:<5} "
                f"{status}"
            )

        print("\nProblemas detectados:", problems)

    engine.dispose()


if __name__ == "__main__":
    validate_postgresql()
