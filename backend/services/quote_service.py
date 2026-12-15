from datetime import datetime

from ..exceptions import (
    NotFoundError,
    ConflictError,
    BusinessValidationError,
)
from sqlalchemy.orm import Session, joinedload

from ..integrations import sync_quote_status_to_pipedrive
from ..money import decimal_json, money
from ..models import Quote, QuoteAdjustment, TravelRequest
from ..schemas import ApprovalRequest, QuotePriceUpdate
##Nuevo imports
from .payment_service import create_quote_checkout
from .mercadopago_service import MercadoPagoError
from .email_service import send_payment_email, EmailServiceError
from .currency_service import CurrencyConversionError

def _quote_dict(quote: Quote):
    return {
        "quote_id": quote.id,
        "created_at": quote.created_at,
        "request_id": quote.request_id,
        "destination": quote.request.destination,
        "destinations": quote.request.destinations,
        "travel_period": quote.request.travel_period,
        "duration_days": quote.request.duration_days,
        "style": quote.request.travel_style,
        "travel_motives": quote.request.travel_motives,
        "travelers": quote.request.travelers,
        "include_accommodation": quote.request.include_accommodation,
        "accommodation_preferences": quote.request.accommodation_preferences,
        "customer": quote.request.customer.name,
        "email": quote.request.customer.email,
        "origin": quote.request.customer.origin,
        "total": decimal_json(quote.total),
        "breakdown": quote.breakdown,
        "is_demo": quote.is_demo,
        "status": quote.status,
        "approved_by": quote.approved_by,
        "approved_at": quote.approved_at,
        "rejected_by": quote.rejected_by,
        "rejected_at": quote.rejected_at,
        "rejection_reason": quote.rejection_reason,
        "pipedrive_deal_id": quote.pipedrive_deal_id,
        "integration_sync_status": quote.request.integration_sync_status,
    }


def list_pending_quotes(db: Session):
    quotes = (
        db.query(Quote)
        .options(
            joinedload(Quote.request)
            .joinedload(TravelRequest.customer)
        )
        .filter(Quote.status == "PENDING_HITL")
        .order_by(Quote.created_at.asc())
        .all()
    )
    return [_quote_dict(quote) for quote in quotes]


def list_quote_history(db: Session):
    quotes = (
        db.query(Quote)
        .options(
            joinedload(Quote.request)
            .joinedload(TravelRequest.customer)
        )
        .filter(Quote.status.in_(["APPROVED", "REJECTED"]))
        .order_by(Quote.created_at.desc())
        .all()
    )
    return [_quote_dict(quote) for quote in quotes]


def adjust_quote_price(quote_id: int, data: QuotePriceUpdate, db: Session, username: str):
    quote = db.query(Quote).filter(Quote.id == quote_id).with_for_update().first()
    if not quote:
        raise NotFoundError('Cotización no encontrada.')
    if quote.status != "PENDING_HITL":
        raise ConflictError('Solo se puede editar una cotización pendiente.')

    previous_total = money(quote.total)
    quote.total = money(data.total)
    quote.breakdown = decimal_json(
        {
            **(quote.breakdown or {}),
            "previous_total": previous_total,
            "operator_adjustment": money(
                quote.total - previous_total
            ),
            "adjustment_reason": data.reason,
            "total": quote.total,
        }
    )
    db.add(
        QuoteAdjustment(
            quote_id=quote.id,
            changed_by=username,
            previous_total=previous_total,
            new_total=quote.total,
            reason=data.reason,
        )
    )
    db.commit()

    synced = sync_quote_status_to_pipedrive(db, quote)

    return {
        "quote_id": quote.id,
        "total": decimal_json(quote.total),
        "breakdown": quote.breakdown,
        "pipedrive_sync": (
            "synced" if synced else "pending_retry"
        ),
    }


##actualizado
def decide_quote(quote_id: int, data: ApprovalRequest, db: Session, username: str):
    quote = db.query(Quote).filter(Quote.id == quote_id).with_for_update().first()

    if not quote:
        raise NotFoundError("Cotización no encontrada.")

    if quote.status != "PENDING_HITL":
        raise ConflictError("La cotización ya fue procesada.")

    if not data.approved and not data.rejection_reason:
        raise BusinessValidationError("El motivo del rechazo es obligatorio.")

    now = datetime.utcnow()

    if data.approved:
        quote.status = "APPROVED"
        quote.request.status = "APPROVED"
        quote.approved_by = username
        quote.approved_at = now
    else:
        quote.status = "REJECTED"
        quote.request.status = "REJECTED"
        quote.rejected_by = username
        quote.rejected_at = now
        quote.rejection_reason = data.rejection_reason

    # La decisión queda guardada antes de iniciar las integraciones.
    db.commit()

    synced = sync_quote_status_to_pipedrive(db, quote)

    result = {
        "message": "Cotización aprobada." if data.approved else "Cotización rechazada.",
        "quote_id": quote.id,
        "status": quote.status,
        "total": decimal_json(quote.total),
        "pipedrive_sync": "synced" if synced else "pending_retry",
    }

    # Solo se genera el checkout y se envía el correo si fue aprobada.
    if data.approved:
        try:
            checkout = create_quote_checkout(quote, db)

            result["payment_status"] = "checkout_created"
            result["checkout_url"] = checkout["checkout_url"]

            customer = quote.request.customer

            try:
                send_payment_email(
                    customer_name=customer.name,
                    customer_email=customer.email,
                    quote_id=quote.id,
                    original_amount=checkout["original_amount"],
                    original_currency=checkout["original_currency"],
                    charged_amount=checkout["charged_amount"],
                    charged_currency=checkout["charged_currency"],
                    checkout_url=checkout["checkout_url"],
                )

                result["email_status"] = "sent"

            except EmailServiceError as exc:
                result["email_status"] = "failed"
                result["email_error"] = str(exc)

        except (MercadoPagoError, CurrencyConversionError, ConflictError) as exc:
            result["payment_status"] = "failed"
            result["payment_error"] = str(exc)
            result["email_status"] = "not_sent"

    return result



def retry_quote_sync(request_id: int, db: Session):
    request = (
        db.query(TravelRequest)
        .filter(TravelRequest.id == request_id)
        .first()
    )

    if not request:
        raise NotFoundError('Solicitud no encontrada.')

    quote = (
        db.query(Quote)
        .filter(Quote.request_id == request_id)
        .first()
    )

    if not quote:
        raise ConflictError('La solicitud aún no tiene cotización.')

    synced = sync_quote_status_to_pipedrive(db, quote)

    return {
        "request_id": request.id,
        "status": request.integration_sync_status,
        "synced": synced,
    }
