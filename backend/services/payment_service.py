from ..exceptions import (
    NotFoundError,
    ConflictError,
    BusinessValidationError,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..money import money
from ..models import IntegrationEvent, Payment, Quote
from ..schemas import PaymentRequest


def prepare_demo_payment(data: PaymentRequest, db: Session, username: str):
    quote = db.query(Quote).filter(Quote.id == data.quote_id).with_for_update().first()
    if not quote:
        raise NotFoundError('Cotización no encontrada.')
    if quote.status != "APPROVED":
        raise ConflictError('El pago está bloqueado hasta la aprobación Human-in-the-Loop.')
    if data.amount > quote.total:
        raise BusinessValidationError('El monto supera el total aprobado.')
    if db.query(Payment).filter(Payment.quote_id == quote.id).first():
        raise ConflictError('Ya existe un pago registrado para esta cotización.')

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
        raise ConflictError('Ya existe un pago registrado para esta cotización.') from exc
    db.refresh(payment)
    return {
        "payment_id": payment.id,
        "status": payment.status,
        "provider": payment.provider,
        "external_transaction_id": payment.external_transaction_id,
        "message": "Pago preparado en modo DEMO. No se realizó ningún cobro.",
    }
