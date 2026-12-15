##Nuevo
import uuid
from decimal import Decimal

import httpx

from ..config import get_setting


class MercadoPagoError(Exception):
    pass


def create_checkout_order(
    quote_id: int,
    amount: Decimal,
    customer_email: str,
    description: str,
) -> dict:
    token = get_setting("MERCADOPAGO_ACCESS_TOKEN").strip()

    if not token:
        raise MercadoPagoError("MERCADOPAGO_ACCESS_TOKEN no está configurado.")

    amount = Decimal(str(amount))

    if amount <= 0:
        raise MercadoPagoError("El monto debe ser mayor que cero.")

    payload = {
        "type": "online",
        "processing_mode": "manual",
        "total_amount": str(amount.quantize(Decimal("1"))),
        "external_reference": f"travel_quote_{quote_id}",
        "payer": {
            "email": customer_email,
        },
        "items": [
            {
                "title": description[:250],
                "quantity": 1,
                "unit_price": str(amount.quantize(Decimal("1"))),
            }
        ],
    }

    try:
        response = httpx.post(
            "https://api.mercadopago.com/v1/orders",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "X-Idempotency-Key": str(
                    uuid.uuid5(uuid.NAMESPACE_URL, f"travelbeyondtours-quote-{quote_id}")
),
            },
            json=payload,
            timeout=30,
        )

        if response.status_code not in (200, 201):
            raise MercadoPagoError(
                f"Mercado Pago respondió HTTP {response.status_code}: "
                f"{response.text[:1000]}"
            )

        data = response.json()
        checkout_url = data.get("checkout_url")

        if not checkout_url:
            raise MercadoPagoError(
                "Mercado Pago no devolvió checkout_url."
            )

        return {
            "order_id": data.get("id"),
            "checkout_url": checkout_url,
            "status": data.get("status", "created"),
        }

    except httpx.HTTPError as exc:
        raise MercadoPagoError(
            "No fue posible conectar con Mercado Pago."
        ) from exc
