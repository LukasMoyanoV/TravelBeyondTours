import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import (
    SESSION_COOKIE,
    SESSION_MAX_AGE_SECONDS,
    allowed_origins,
    authenticate_operator,
    create_session,
    credentials_configured,
    require_operator,
)
from .database import get_db
from .integrations import (
    google_maps_status,
    pipedrive_status,
    stripe_status,
    sync_journey_to_pipedrive,
    sync_quote_status_to_pipedrive,
    whatsapp_status,
)
from .migrations import migrate_database
from .models import (
    Customer,
    IntegrationEvent,
    Itinerary,
    Payment,
    Quote,
    QuoteAdjustment,
    TariffCard,
    Tour,
    TourInquiry,
    TravelRequest,
)
from .schemas import (
    ApprovalRequest,
    JourneyRequest,
    OperatorLogin,
    PaymentRequest,
    QuotePriceUpdate,
    TourInquiryRequest,
)
from .services import NoTariffAvailable, calculate_quote

load_dotenv()


@asynccontextmanager
async def lifespan(_: FastAPI):
    migrate_database()
    yield


app = FastAPI(
    title="Travel Beyond Tours API",
    version="2.0.0",
    description="API modular para Design My Journey y gestión HITL.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def enforce_operator_origin(request: Request, call_next):
    if request.url.path.startswith("/api/operator/") and request.method in {
        "POST",
        "PATCH",
        "DELETE",
    }:
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") not in allowed_origins():
            return Response(status_code=403, content="Origen no permitido.")
    return await call_next(request)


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
        "total": quote.total,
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


def _tour_price(db: Session, tour: Tour):
    tariff = (
        db.query(TariffCard)
        .filter(
            TariffCard.active.is_(True),
            TariffCard.destination == tour.destination,
            TariffCard.travel_style == "*",
        )
        .order_by(TariffCard.public_rate.asc())
        .first()
    )
    if not tariff:
        return {"base_price": None, "price_is_demo": None}
    return {
        "base_price": tariff.public_rate,
        "price_is_demo": tariff.is_demo,
        "currency": tariff.currency,
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Travel Beyond Tours"}


@app.get("/api/integrations")
def integrations():
    return {
        "google_maps": google_maps_status(),
        "stripe": stripe_status(),
        "pipedrive": pipedrive_status(),
        "whatsapp": whatsapp_status(),
    }


@app.get("/api/public-config")
def public_config():
    phone_number = "".join(
        character
        for character in os.getenv("WHATSAPP_PHONE_NUMBER", "")
        if character.isdigit()
    )
    return {"whatsapp_phone_number": phone_number or None}


@app.get("/api/tours")
def get_tours(db: Session = Depends(get_db)):
    tours = db.query(Tour).all()
    return [
        {
            "id": tour.id,
            "name": tour.name,
            "destination": tour.destination,
            "category": tour.category,
            "description": tour.description,
            **_tour_price(db, tour),
            "duration_days": tour.duration_days,
            "image_url": tour.image_url,
        }
        for tour in tours
    ]


@app.get("/api/tours/{tour_id}")
def get_tour(tour_id: int, db: Session = Depends(get_db)):
    tour = db.query(Tour).filter(Tour.id == tour_id).first()
    if not tour:
        raise HTTPException(404, "Tour no encontrado.")

    return {
        "id": tour.id,
        "name": tour.name,
        "destination": tour.destination,
        "category": tour.category,
        "description": tour.description,
        **_tour_price(db, tour),
        "duration_days": tour.duration_days,
        "itinerary": [
            {"day": item.day_number, "title": item.title, "description": item.description}
            for item in sorted(tour.itineraries, key=lambda item: item.day_number)
        ],
    }


@app.post("/api/journey", status_code=201)
def create_journey(data: JourneyRequest, db: Session = Depends(get_db)):
    pricing_destinations = [
        "Flexible itinerary"
        if destination.casefold() in {"i'm not sure yet", "not sure yet"}
        else destination
        for destination in data.destinations
    ]
    try:
        values = calculate_quote(
            db,
            data.travelers,
            data.travel_style,
            data.destination,
            data.travel_period,
            duration_days=data.duration_days,
            destinations=pricing_destinations,
            motives=data.travel_motives,
            include_accommodation=data.include_accommodation,
        )
    except NoTariffAvailable:
        values = None

    customer = Customer(
        name=f"{data.first_name} {data.last_name}".strip(),
        first_name=data.first_name,
        last_name=data.last_name,
        email=str(data.email),
        origin=data.origin,
        country=data.country or data.origin,
        language=data.language,
    )
    db.add(customer)
    db.flush()

    request = TravelRequest(
        customer_id=customer.id,
        destination=data.destination,
        destinations=data.destinations,
        travel_style=data.travel_style,
        travel_motives=data.travel_motives,
        start_date=data.travel_period[:30],
        travel_period=data.travel_period,
        duration_days=data.duration_days,
        travelers=data.travelers,
        include_accommodation=data.include_accommodation,
        accommodation_preferences=data.accommodation_preferences,
        special_requirements=data.message,
        language=data.language,
        consent=data.consent,
        consent_at=datetime.utcnow(),
        consent_version=os.getenv(
            "PRIVACY_NOTICE_VERSION", "provisional-2026-11"
        ),
        
        status=(
            "QUOTE_PENDING_HITL"
            if values is not None
            else "PENDING_MANUAL_QUOTE"
        ),
        integration_sync_status="pending",
    )
    db.add(request)
    db.flush()

   
    quote = None

    if values is not None:
        quote = Quote(
            request_id=request.id,
            **values,
            status="PENDING_HITL",
        )
        db.add(quote)

    db.commit()
    db.refresh(request)

    if quote is not None:
        db.refresh(quote)
        sync_journey_to_pipedrive(db, request, quote)

    return {
        "message": (
            "Solicitud recibida correctamente. "
            "Nuestro equipo revisará tu solicitud."
        ),
        "response_time": (
            "Nuestro equipo responderá dentro de 2 días hábiles."
        ),
        "request_id": request.id,
        "status": request.status,
    }




@app.post("/api/tour-inquiries", status_code=201)
def create_tour_inquiry(
    data: TourInquiryRequest,
    db: Session = Depends(get_db),
):
    inquiry = TourInquiry(
        first_name=data.first_name,
        last_name=data.last_name,
        email=str(data.email),
        tour_name=data.tour_name,
        message=data.message,
        language=data.language,
        consent=data.consent,
        consent_at=datetime.utcnow(),
        consent_version=os.getenv(
            "PRIVACY_NOTICE_VERSION", "provisional-2026-11"
        ),
    )
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    return {
        "message": "Recibimos tu mensaje sobre el tour.",
        "inquiry_id": inquiry.id,
    }


@app.post("/api/operator/auth/login")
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


@app.post("/api/operator/auth/logout")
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


@app.get("/api/operator/auth/me")
def operator_me(username: str = Depends(require_operator)):
    return {"username": username}



@app.get("/api/operator/requests/manual")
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


@app.get("/api/operator/requests/manual")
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
            "include_accommodation": (
                request.include_accommodation
            ),
            "accommodation_preferences": (
                request.accommodation_preferences
            ),
            "special_requirements": (
                request.special_requirements
            ),
            "language": request.language,
            "status": request.status,
            "created_at": request.created_at,
        }
        for request in requests
    ]


@app.get("/api/operator/quotes/history")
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


@app.get("/api/operator/tour-inquiries")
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


@app.patch("/api/operator/quotes/{quote_id}/price")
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

    previous_total = quote.total
    quote.total = round(data.total, 2)
    quote.breakdown = {
        **(quote.breakdown or {}),
        "previous_total": previous_total,
        "operator_adjustment": round(data.total - previous_total, 2),
        "adjustment_reason": data.reason,
        "total": quote.total,
    }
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
    return {"quote_id": quote.id, "total": quote.total, "breakdown": quote.breakdown}


@app.post("/api/operator/quotes/{quote_id}/approval")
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

    synced = sync_quote_status_to_pipedrive(db, quote, data.approved)
    return {
        "message": "Cotización aprobada." if data.approved else "Cotización rechazada.",
        "quote_id": quote.id,
        "status": quote.status,
        "total": quote.total,
        "pipedrive_sync": "synced" if synced else "pending_retry",
    }


@app.post("/api/operator/requests/{request_id}/pipedrive-retry")
def retry_pipedrive_sync(
    request_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_operator),
):
    request = db.query(TravelRequest).filter(TravelRequest.id == request_id).first()
    if not request:
        raise HTTPException(404, "Solicitud no encontrada.")
    quote = db.query(Quote).filter(Quote.request_id == request_id).first()
    if not quote:
        raise HTTPException(409, "La solicitud aún no tiene cotización.")

    if quote.pipedrive_deal_id is None:
        synced = sync_journey_to_pipedrive(db, request, quote)
        if synced and quote.status != "PENDING_HITL":
            synced = sync_quote_status_to_pipedrive(
                db,
                quote,
                approved=quote.status == "APPROVED",
            )
    else:
        synced = sync_quote_status_to_pipedrive(
            db,
            quote,
            approved=quote.status == "APPROVED",
        )
    return {
        "request_id": request.id,
        "status": request.integration_sync_status,
        "synced": synced,
    }


@app.get("/api/operator/integration-events")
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


@app.post("/api/payments", status_code=201)
def create_payment(data: PaymentRequest, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == data.quote_id).first()
    if not quote:
        raise HTTPException(404, "Cotización no encontrada.")
    if quote.status != "APPROVED":
        raise HTTPException(
            409,
            "El pago está bloqueado hasta la aprobación Human-in-the-Loop.",
        )
    if data.amount > quote.total:
        raise HTTPException(422, "El monto supera el total aprobado.")
    if db.query(Payment).filter(Payment.quote_id == quote.id).first():
        raise HTTPException(409, "Ya existe un pago registrado para esta cotización.")

    payment = Payment(
        quote_id=quote.id,
        amount=round(data.amount, 2),
        status="PENDING",
        provider="DEMO",
    )
    db.add(payment)
    db.add(
        IntegrationEvent(
            provider="demo-payment",
            event_type="payment_prepared",
            status="succeeded",
            quote_id=quote.id,
            message="Pago registrado en modo DEMO; no se cobró dinero.",
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409,
            "Ya existe un pago registrado para esta cotización.",
        ) from exc
    db.refresh(payment)
    return {
        "payment_id": payment.id,
        "status": payment.status,
        "provider": payment.provider,
        "external_transaction_id": payment.external_transaction_id,
        "message": "Pago preparado en modo DEMO. No se realizó ningún cobro.",
    }




frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
