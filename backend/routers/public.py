from ..config import get_setting


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..integrations import (
    google_maps_status,
    pipedrive_status,
    stripe_status,
    whatsapp_status,
)
from ..money import decimal_json
from ..models import TariffCard, Tour


router = APIRouter()


def _tour_price(db: Session, tour: Tour):
    tariff = (
        db.query(TariffCard)
        .filter(
            TariffCard.active.is_(True),
            TariffCard.destination == tour.destination,
            TariffCard.travel_style == "*",
        )
        .order_by(
            TariffCard.public_rate.asc(),
            TariffCard.id.asc(),
        )
        .first()
    )
    if not tariff:
        return {
            "base_price": None,
            "price_is_demo": None,
        }
    return {
        "base_price": decimal_json(tariff.public_rate),
        "price_is_demo": tariff.is_demo,
        "currency": tariff.currency,
    }


@router.get("/api/health")
def health():
    return {"status": "ok", "service": "Travel Beyond Tours"}


@router.get("/api/integrations")
def integrations():
    return {
        "google_maps": google_maps_status(),
        "stripe": stripe_status(),
        "pipedrive": pipedrive_status(),
        "whatsapp": whatsapp_status(),
    }


@router.get("/api/public-config")
def public_config():
    phone_number = "".join(
        character
        for character in get_setting('WHATSAPP_PHONE_NUMBER')
        if character.isdigit()
    )
    return {"whatsapp_phone_number": phone_number or None}



@router.get("/api/tours")
def get_tours(db: Session = Depends(get_db)):
    tours = db.query(Tour).filter(Tour.is_active.is_(True)).order_by(Tour.id).all()

    if not tours:
        return []

    destinations = {
        tour.destination for tour in tours
    }

    tariffs = (
        db.query(TariffCard)
        .filter(
            TariffCard.active.is_(True),
            TariffCard.destination.in_(destinations),
            TariffCard.travel_style == "*",
        )
        .order_by(
            TariffCard.public_rate.asc(),
            TariffCard.id.asc(),
        )
        .all()
    )

    prices = {}

    for tariff in tariffs:
        if tariff.destination not in prices:
            prices[tariff.destination] = {
                "base_price": decimal_json(
                    tariff.public_rate
                ),
                "price_is_demo": tariff.is_demo,
                "currency": tariff.currency,
            }

    return [
        {
            "id": tour.id,
            "name": tour.name,
            "destination": tour.destination,
            "category": tour.category,
            "description": tour.description,
            "translations": tour.translations or {},
            **prices.get(
                tour.destination,
                {
                    "base_price": None,
                    "price_is_demo": None,
                },
            ),
            "duration_days": tour.duration_days,
            "image_url": tour.image_url,
        }
        for tour in tours
    ]


@router.get("/api/tours/{tour_id}")
def get_tour(tour_id: int, db: Session = Depends(get_db)):
    tour = db.query(Tour).filter(Tour.id == tour_id, Tour.is_active.is_(True)).first()
    if not tour:
        raise HTTPException(404, "Tour no encontrado.")

    return {
        "id": tour.id,
        "name": tour.name,
        "destination": tour.destination,
        "category": tour.category,
        "description": tour.description,
        "translations": tour.translations or {},
        **_tour_price(db, tour),
        "duration_days": tour.duration_days,
        "itinerary": [
            {"day": item.day_number, "title": item.title, "description": item.description}
            for item in sorted(tour.itineraries, key=lambda item: item.day_number)
        ],
    }
