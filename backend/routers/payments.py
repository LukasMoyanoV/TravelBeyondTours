from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import require_operator
from ..database import get_db
from ..money import money
from ..models import IntegrationEvent, Payment, Quote
from ..schemas import PaymentRequest

from ..services.payment_service import (
    prepare_demo_payment,
)

router = APIRouter()


@router.post("/api/operator/payments", status_code=201)
def create_payment(
    data: PaymentRequest,
    db: Session = Depends(get_db),
    username: str = Depends(require_operator),
):
    return prepare_demo_payment(data, db, username)
