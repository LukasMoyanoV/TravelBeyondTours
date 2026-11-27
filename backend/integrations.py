import os
from decimal import Decimal
from typing import Optional

import httpx
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from .models import IntegrationEvent, Quote, TravelRequest

load_dotenv()


class PipedriveError(RuntimeError):
    pass


class PipedriveClient:
    def __init__(self):
        self.token = os.getenv("PIPEDRIVE_API_TOKEN", "")
        self.base_url = os.getenv("PIPEDRIVE_API_BASE_URL", "").rstrip("/")
        self.source_label_id = os.getenv("PIPEDRIVE_SOURCE_LABEL_ID", "")
        if not self.token or not self.base_url or not self.source_label_id:
            raise PipedriveError(
                "Pipedrive requiere PIPEDRIVE_API_TOKEN, "
                "PIPEDRIVE_API_BASE_URL y PIPEDRIVE_SOURCE_LABEL_ID."
            )

    def _request(self, method: str, path: str, payload: Optional[dict] = None) -> dict:
        try:
            response = httpx.request(
                method,
                f"{self.base_url}/{path.lstrip('/')}",
                params={"api_token": self.token},
                json=payload,
                timeout=10.0,
            )
            response.raise_for_status()
            body = response.json()
        except (httpx.RequestError, httpx.HTTPStatusError, ValueError) as exc:
            status_code = getattr(getattr(exc, "response", None), "status_code", None)
            suffix = f" (HTTP {status_code})" if status_code else ""
            raise PipedriveError(f"La solicitud a Pipedrive falló{suffix}.") from exc

        if not body.get("success", False) or not isinstance(body.get("data"), dict):
            raise PipedriveError("Pipedrive rechazó la operación solicitada.")
        return body["data"]

    def create_person(self, name: str, email: str) -> int:
        result = self._request(
            "POST",
            "/persons",
            {"name": name, "emails": [{"value": email, "primary": True}]},
        )
        return int(result["id"])

    def create_deal(
        self,
        request: TravelRequest,
        quote: Quote,
        person_id: int,
    ) -> int:
        deal = {
            "title": (
                f"Design My Journey #{request.id} - "
                f"{request.destination} - {request.customer.name}"
            ),
            "person_id": person_id,
            "label_ids": [int(self.source_label_id)],
            "value": float(quote.total),
            "currency": quote.breakdown.get("currency", "USD"),
        }
        new_stage_id = os.getenv("PIPEDRIVE_NEW_STAGE_ID")
        if new_stage_id:
            deal["stage_id"] = int(new_stage_id)
        result = self._request("POST", "/deals", deal)
        return int(result["id"])

    
    def update_deal_status(
        self,
        deal_id: int,
        quote_status: str,
        total: Decimal,
    ) -> None:

        if quote_status == "PENDING_HITL":
            payload = {
                "status": "open",
                "value": float(total),
            }

            stage_id = os.getenv("PIPEDRIVE_NEW_STAGE_ID")

        elif quote_status == "APPROVED":
            payload = {
                "status": "open",
                "value": float(total),
            }

            stage_id = os.getenv("PIPEDRIVE_APPROVED_STAGE_ID")

        elif quote_status == "REJECTED":
            payload = {
                "status": "lost",
                "value": float(total),
            }

            stage_id = None

        else:
            raise PipedriveError(
                f"Estado de cotización no compatible: {quote_status}"
            )

        if stage_id:
            payload["stage_id"] = int(stage_id)

        self._request(
            "PATCH",
            f"/deals/{deal_id}",
            payload,
        )


def _record_event(
    db: Session,
    *,
    event_type: str,
    status: str,
    request: TravelRequest,
    quote: Optional[Quote] = None,
    external_id: Optional[str] = None,
    message: Optional[str] = None,
) -> None:
    db.add(
        IntegrationEvent(
            provider="pipedrive",
            event_type=event_type,
            status=status,
            request_id=request.id,
            quote_id=quote.id if quote else None,
            external_id=external_id,
            message=message,
        )
    )


def _set_sync_error(
    db: Session,
    request: TravelRequest,
    quote: Optional[Quote],
    event_type: str,
    exc: PipedriveError,
) -> bool:
    request.integration_sync_status = "pending"
    request.integration_sync_error = str(exc)
    _record_event(
        db,
        event_type=event_type,
        status="failed",
        request=request,
        quote=quote,
        message=str(exc),
    )
    db.commit()
    return False


def sync_journey_to_pipedrive(
    db: Session,
    request: TravelRequest,
    quote: Quote,
) -> bool:
    try:
        client = PipedriveClient()
        if request.pipedrive_person_id is None:
            person_id = client.create_person(
                request.customer.name,
                request.customer.email,
            )
            request.pipedrive_person_id = person_id
            db.commit()

        if quote.pipedrive_deal_id is None:
            quote.pipedrive_deal_id = client.create_deal(
                request,
                quote,
                request.pipedrive_person_id,
            )

        request.integration_sync_status = "synced"
        request.integration_sync_error = None
        _record_event(
            db,
            event_type="create_person_and_deal",
            status="succeeded",
            request=request,
            quote=quote,
            external_id=str(quote.pipedrive_deal_id),
        )
        db.commit()
        return True
    except (PipedriveError, KeyError, TypeError, ValueError) as exc:
        return _set_sync_error(
            db, request, quote, "create_person_and_deal", PipedriveError(str(exc))
        )
    
def sync_quote_status_to_pipedrive(
    db: Session,
    quote: Quote,) -> bool:

    request = quote.request

    try:
        if quote.pipedrive_deal_id is None:
            synced = sync_journey_to_pipedrive(
                db,
                request,
                quote,
            )

            if not synced:
                return False

        client = PipedriveClient()

        client.update_deal_status(
            deal_id=quote.pipedrive_deal_id,
            quote_status=quote.status,
            total=quote.total,
        )

        request.integration_sync_status = "synced"
        request.integration_sync_error = None

        _record_event(
            db,
            event_type="update_deal_status",
            status="succeeded",
            request=request,
            quote=quote,
            external_id=str(quote.pipedrive_deal_id),
        )

        db.commit()

        return True

    except (
        PipedriveError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:

        return _set_sync_error(
            db,
            request,
            quote,
            "update_deal_status",
            PipedriveError(str(exc)),
        )


def google_maps_status():
    return {
        "configured": bool(os.getenv("GOOGLE_MAPS_API_KEY")),
        "provider": "Google Maps",
    }


def stripe_status():
    return {
        "configured": bool(os.getenv("STRIPE_SECRET_KEY")),
        "provider": "Stripe",
        "mode": "demo" if not os.getenv("STRIPE_SECRET_KEY") else "sandbox-ready",
    }


def pipedrive_status():
    configured = all(
        os.getenv(key)
        for key in (
            "PIPEDRIVE_API_TOKEN",
            "PIPEDRIVE_API_BASE_URL",
            "PIPEDRIVE_SOURCE_LABEL_ID",
        )
    )
    return {
        "configured": bool(configured),
        "provider": "Pipedrive",
        "mode": "sandbox" if configured else "pending-configuration",
    }


def whatsapp_status():
    return {
        "configured": bool(os.getenv("WHATSAPP_PHONE_NUMBER")),
        "provider": "WhatsApp Business",
    }
