##nuevo
import httpx
from html import escape

from ..config import get_setting


class EmailServiceError(Exception):
    pass


def send_payment_email(
    customer_name: str,
    customer_email: str,
    quote_id: int,
    original_amount: str,
    original_currency: str,
    charged_amount: str,
    charged_currency: str,
    checkout_url: str,
) -> dict:
    api_key = get_setting("BREVO_API_KEY").strip()
    sender_email = get_setting("BREVO_SENDER_EMAIL").strip()
    sender_name = get_setting("BREVO_SENDER_NAME").strip()

    if not api_key or not sender_email:
        raise EmailServiceError(
            "La configuración de Brevo está incompleta."
        )

    name = escape(customer_name or "Cliente")
    original = escape(f"{original_amount} {original_currency}")
    charged = escape(f"{charged_amount} {charged_currency}")
    safe_url = escape(checkout_url, quote=True)

    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2>Tu cotización ha sido aprobada</h2>
        <p>Hola {name},</p>
        <p>Tu cotización #{quote_id} de TravelBeyondTours
        ha sido aprobada.</p>
        <p><strong>Total cotizado:</strong> {original}</p>
        <p><strong>Total a pagar:</strong> {charged}</p>
        <p>Para completar tu reserva, ingresa al siguiente enlace:</p>
        <p>
          <a href="{safe_url}"
             style="display:inline-block;padding:12px 22px;
                    background:#1769aa;color:#fff;
                    text-decoration:none;border-radius:5px;">
            Pagar ahora
          </a>
        </p>
        <p>Si el botón no funciona, copia este enlace en tu navegador:</p>
        <p>{safe_url}</p>
        <p>TravelBeyondTours</p>
      </body>
    </html>
    """

    payload = {
        "sender": {
            "name": sender_name or "TravelBeyondTours",
            "email": sender_email,
        },
        "to": [
            {
                "email": customer_email,
                "name": customer_name or "Cliente",
            }
        ],
        "subject": f"Tu cotización #{quote_id} está aprobada",
        "htmlContent": html,
    }

    try:
        response = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "accept": "application/json",
                "api-key": api_key,
                "content-type": "application/json",
            },
            json=payload,
            timeout=20,
        )

        if response.status_code not in (200, 201, 202):
            raise EmailServiceError(
                f"Brevo respondió HTTP {response.status_code}: "
                f"{response.text[:1000]}"
            )

        return response.json()

    except httpx.HTTPError as exc:
        raise EmailServiceError(
            "No fue posible conectar con Brevo."
        ) from exc
