##editado
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import httpx

SUPPORTED_CURRENCIES = {"CLP", "USD", "EUR", "BRL"}
RATE_SOURCE = "Frankfurter API"


class CurrencyConversionError(Exception):
    pass


def convert_to_clp(amount: Decimal, currency: str) -> dict:
    currency = currency.upper()

    if currency not in SUPPORTED_CURRENCIES:
        raise CurrencyConversionError(
            f"Moneda no soportada: {currency}"
        )

    amount = Decimal(str(amount))

    if amount <= 0:
        raise CurrencyConversionError("El importe debe ser positivo.")

    if currency == "CLP":
        rate = Decimal("1")
        rate_date = date.today()
    else:
        try:
            response = httpx.get(
                f"https://api.frankfurter.dev/v2/rate/{currency}/CLP",
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()

            rate = Decimal(str(data["rate"]))
            rate_date = date.fromisoformat(data["date"])

        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise CurrencyConversionError(
                "No fue posible obtener el tipo de cambio."
            ) from exc

    charged_amount = (amount * rate).quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP,
    )

    if charged_amount <= 0:
        raise CurrencyConversionError(
            "El importe convertido no es válido."
        )

    return {
        "original_amount": amount,
        "original_currency": currency,
        "charged_amount": charged_amount,
        "charged_currency": "CLP",
        "exchange_rate": rate,
        "exchange_rate_date": rate_date,
        "exchange_rate_source": RATE_SOURCE,
    }
