from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import JourneyRequest, TourInquiryRequest
from ..services.journey_service import (
    submit_journey,
    submit_tour_inquiry,
)

router = APIRouter()


@router.post("/api/journey", status_code=201)
def create_journey(data: JourneyRequest, db: Session = Depends(get_db)):
    return submit_journey(data, db)


@router.post("/api/tour-inquiries", status_code=201)
def create_tour_inquiry(
    data: TourInquiryRequest,
    db: Session = Depends(get_db),
):
    return submit_tour_inquiry(data, db)
