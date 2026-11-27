
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
RATE_PRECISION = Decimal("0.000001")


def to_decimal(value) -> Decimal:
    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def money(value) -> Decimal:
    return to_decimal(value).quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )


def decimal_json(value):
    """Conserva la precisión decimal en estructuras JSON."""

    if isinstance(value, Decimal):
        return format(value, "f")

    if isinstance(value, dict):
        return {
            key: decimal_json(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            decimal_json(item)
            for item in value
        ]

    return value
