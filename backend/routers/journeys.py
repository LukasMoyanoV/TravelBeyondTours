import os
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..integrations import sync_journey_to_pipedrive
from ..models import (
    Customer,
    Quote,
    TourInquiry,
    TravelRequest,
)
from ..schemas import (
    JourneyRequest,
    TourInquiryRequest,
)
from ..services import (
    NoTariffAvailable,
    calculate_quote,
)

router = APIRouter()


@router.post("/api/journey", status_code=201)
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


@router.post("/api/tour-inquiries", status_code=201)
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
