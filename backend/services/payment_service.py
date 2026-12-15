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

##Nevos imports
from decimal import Decimal
from .currency_service import convert_to_clp
from .mercadopago_service import create_checkout_order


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


def create_quote_checkout(quote, db: Session):
    """
    Crea el checkout de una cotización aprobada y registra el pago.
    El monto original se conserva; Mercado Pago cobra en CLP.
    """

    if quote.status != "APPROVED":
        raise BusinessValidationError(
            "La cotización debe estar aprobada."
        )

    existing = (
        db.query(Payment)
        .filter(Payment.quote_id == quote.id)
        .first()
    )

    if existing:
        if existing.checkout_url:
            return {
                "payment_id": existing.id,
                "checkout_url": existing.checkout_url,
                "status": existing.status,
                "original_amount": str(existing.amount),
                "original_currency": existing.currency,
                "charged_amount": str(existing.charged_amount),
                "charged_currency": existing.charged_currency,
                "already_exists": True,
            }
        breakdown = quote.breakdown or {}
        currency = str(breakdown.get("currency", "CLP")).upper()

        conversion = convert_to_clp(
            Decimal(str(quote.total)),
            currency,
        )

    breakdown = quote.breakdown or {}
    currency = str^(breakdown.get^("currency", "CLP"^)^).upper^(^)

    conversion = convert_to_clp^\(
        Decimal^(str^(quote.total^)^),
        currency,
    ^\)

    customer = quote.request.customer

    order = create_checkout_order(
        quote_id=quote.id,
        amount=conversion["charged_amount"],
        customer_email=customer.email,
        description=f"TravelBeyondTours - Cotización #{quote.id}",
    )

    payment = Payment(
        quote_id=quote.id,
        amount=money(quote.total),
        currency=currency,
        charged_amount=conversion["charged_amount"],
        charged_currency="CLP",
        exchange_rate=conversion["exchange_rate"],
        exchange_rate_date=conversion["exchange_rate_date"],
        exchange_rate_source=conversion["exchange_rate_source"],
        order_id=order["order_id"],
        checkout_url=order["checkout_url"],
        provider="MERCADOPAGO",
        environment="sandbox",
        status="PENDING",
        status_detail=order.get("status", "created"),
    )

    db.add(payment)
    db.add(
        IntegrationEvent(
            provider="mercadopago",
            event_type="checkout_created",
            status="succeeded",
            quote_id=quote.id,
            external_id=order["order_id"],
            message="Checkout de Mercado Pago creado correctamente.",
        )
    )

    try:
        db.commit()
        db.refresh(payment)
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "Ya existe un pago para esta cotización."
        ) from exc

    return {
        "payment_id": payment.id,
        "order_id": payment.order_id,
        "checkout_url": payment.checkout_url,
        "status": payment.status,
        "original_amount": str(payment.amount),
        "original_currency": payment.currency,
        "charged_amount": str(payment.charged_amount),
        "charged_currency": payment.charged_currency,
        "already_exists": False,
    }
