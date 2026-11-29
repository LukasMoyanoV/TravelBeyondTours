import os
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..auth import (
    SESSION_COOKIE,
    SESSION_MAX_AGE_SECONDS,
    authenticate_operator,
    create_session,
    credentials_configured,
    require_operator,
)
from ..database import get_db
from ..integrations import sync_quote_status_to_pipedrive
from ..money import decimal_json, money
from ..models import (
    IntegrationEvent,
    Quote,
    QuoteAdjustment,
    TourInquiry,
    TravelRequest,
)
from ..schemas import (
    ApprovalRequest,
    OperatorLogin,
    QuotePriceUpdate,
)

router = APIRouter()


def _quote_dict(quote: Quote):
    return {
        "quote_id": quote.id,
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


@router.post("/api/operator/auth/login")
def operator_login(data: OperatorLogin, response: Response):
    if not credentials_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "Configura OPERATOR_USERNAME, OPERATOR_PASSWORD y "
                "OPERATOR_SESSION_SECRET en .env."
            ),
        )
    if not authenticate_operator(data.username, data.password):
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos.")

    response.set_cookie(
        SESSION_COOKIE,
        create_session(data.username),
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=os.getenv("APP_ENV", "development").lower() == "production",
        samesite="strict",
        path="/api/operator",
    )
    return {"username": data.username}


@router.post("/api/operator/auth/logout")
def operator_logout(
    response: Response,
    _: str = Depends(require_operator),
):
    response.delete_cookie(
        SESSION_COOKIE,
        path="/api/operator",
        httponly=True,
        secure=os.getenv("APP_ENV", "development").lower() == "production",
        samesite="strict",
    )
    return {"message": "Sesión cerrada."}


@router.get("/api/operator/auth/me")
def operator_me(username: str = Depends(require_operator)):
    return {"username": username}


@router.get("/api/operator/requests/manual")
def pending_manual_requests(
    db: Session = Depends(get_db),
    _: str = Depends(require_operator),
):
    requests = (
        db.query(TravelRequest)
        .filter(
            TravelRequest.status == "PENDING_MANUAL_QUOTE"
        )
        .order_by(TravelRequest.created_at.asc())
        .all()
    )

    return [
        {
            "request_id": request.id,
            "customer": request.customer.name,
            "email": request.customer.email,
            "origin": request.customer.origin,
            "destination": request.destination,
            "destinations": request.destinations,
            "travel_motives": request.travel_motives,
            "travel_period": request.travel_period,
            "duration_days": request.duration_days,
            "travelers": request.travelers,
            "include_accommodation": request.include_accommodation,
            "accommodation_preferences": request.accommodation_preferences,
            "special_requirements": request.special_requirements,
            "language": request.language,
            "status": request.status,
            "created_at": request.created_at,
        }
        for request in requests
    ]


@router.get("/api/operator/quotes")
def pending_quotes(
    db: Session = Depends(get_db),
    _: str = Depends(require_operator),
):
    quotes = (
        db.query(Quote)
        .filter(Quote.status == "PENDING_HITL")
        .order_by(Quote.created_at.asc())
        .all()
    )
    return [_quote_dict(quote) for quote in quotes]


@router.get("/api/operator/quotes/history")
def quote_history(
    db: Session = Depends(get_db),
    _: str = Depends(require_operator),
):
    quotes = (
        db.query(Quote)
        .filter(Quote.status.in_(["APPROVED", "REJECTED"]))
        .order_by(Quote.created_at.desc())
        .all()
    )
    return [_quote_dict(quote) for quote in quotes]


@router.get("/api/operator/tour-inquiries")
def tour_inquiries(
    db: Session = Depends(get_db),
    _: str = Depends(require_operator),
):
    inquiries = (
        db.query(TourInquiry)
        .order_by(TourInquiry.created_at.desc(), TourInquiry.id.desc())
        .all()
    )
    return [
        {
            "id": inquiry.id,
            "first_name": inquiry.first_name,
            "last_name": inquiry.last_name,
            "email": inquiry.email,
            "tour_name": inquiry.tour_name,
            "message": inquiry.message,
            "language": inquiry.language,
            "created_at": inquiry.created_at,
        }
        for inquiry in inquiries
    ]


@router.patch("/api/operator/quotes/{quote_id}/price")
def update_quote_price(
    quote_id: int,
    data: QuotePriceUpdate,
    db: Session = Depends(get_db),
    username: str = Depends(require_operator),
):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(404, "Cotización no encontrada.")
    if quote.status != "PENDING_HITL":
        raise HTTPException(409, "Solo se puede editar una cotización pendiente.")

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


@router.post("/api/operator/quotes/{quote_id}/approval")
def process_quote(
    quote_id: int,
    data: ApprovalRequest,
    db: Session = Depends(get_db),
    username: str = Depends(require_operator),
):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(404, "Cotización no encontrada.")
    if quote.status != "PENDING_HITL":
        raise HTTPException(409, "La cotización ya fue procesada.")
    if not data.approved and not data.rejection_reason:
        raise HTTPException(422, "El motivo del rechazo es obligatorio.")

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
    db.commit()

    synced = sync_quote_status_to_pipedrive(db, quote)
    return {
        "message": "Cotización aprobada." if data.approved else "Cotización rechazada.",
        "quote_id": quote.id,
        "status": quote.status,
        "total": decimal_json(quote.total),
        "pipedrive_sync": "synced" if synced else "pending_retry",
    }


@router.post("/api/operator/requests/{request_id}/pipedrive-retry")
def retry_pipedrive_sync(
    request_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_operator),
):

    request = (
        db.query(TravelRequest)
        .filter(TravelRequest.id == request_id)
        .first()
    )

    if not request:
        raise HTTPException(
            404,
            "Solicitud no encontrada.",
        )

    quote = (
        db.query(Quote)
        .filter(Quote.request_id == request_id)
        .first()
    )

    if not quote:
        raise HTTPException(
            409,
            "La solicitud aún no tiene cotización.",
        )

    synced = sync_quote_status_to_pipedrive(db, quote)

    return {
        "request_id": request.id,
        "status": request.integration_sync_status,
        "synced": synced,
    }


@router.get("/api/operator/integration-events")
def integration_events(
    limit: int = 100,
    db: Session = Depends(get_db),
    _: str = Depends(require_operator),
):
    if not 1 <= limit <= 500:
        raise HTTPException(422, "limit debe estar entre 1 y 500.")
    events = (
        db.query(IntegrationEvent)
        .order_by(IntegrationEvent.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "provider": event.provider,
            "event_type": event.event_type,
            "status": event.status,
            "request_id": event.request_id,
            "quote_id": event.quote_id,
            "external_id": event.external_id,
            "message": event.message,
            "created_at": event.created_at,
        }
        for event in events
    ]
