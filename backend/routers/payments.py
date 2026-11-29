from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import require_operator
from ..database import get_db
from ..money import money
from ..models import IntegrationEvent, Payment, Quote
from ..schemas import PaymentRequest

router = APIRouter()


@router.post("/api/operator/payments", status_code=201)
def create_payment(
    data: PaymentRequest,
    db: Session = Depends(get_db),
    username: str = Depends(require_operator),
):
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
        amount=money(data.amount),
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
            message=(
    f"Pago DEMO registrado por {username}. "
    "No se realizó ningún cobro."
),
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
