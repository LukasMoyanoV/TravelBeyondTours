from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


class Tour(Base):
    __tablename__ = "tours"

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    destination = Column(String(150), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(Text, default="")
    base_price = Column(Numeric(14, 2), nullable=False)
    duration_days = Column(Integer, default=1)
    image_url = Column(String(500), default="")
    is_active = Column(Boolean, nullable=False, default=True)
    translations = Column(JSON, nullable=False, default=dict)

    itineraries = relationship(
        "Itinerary", back_populates="tour", cascade="all, delete-orphan"
    )


class Itinerary(Base):
    __tablename__ = "itineraries"

    id = Column(Integer, primary_key=True)
    tour_id = Column(Integer, ForeignKey("tours.id"), nullable=False)
    day_number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")

    tour = relationship("Tour", back_populates="itineraries")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    name = Column(String(201), nullable=False)
    first_name = Column(String(100), nullable=False, default="")
    last_name = Column(String(100), nullable=False, default="")
    email = Column(String(254), nullable=False)
    origin = Column(String(150), nullable=False, default="")
    country = Column(String(150), default="")
    language = Column(String(20), default="en")


class TravelRequest(Base):
    __tablename__ = "travel_requests"

    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    destination = Column(String(500), nullable=False)
    destinations = Column(JSON, nullable=False, default=list)
    travel_style = Column(String(500), nullable=False)
    travel_motives = Column(JSON, nullable=False, default=list)
    start_date = Column(String(30), nullable=False)
    travel_period = Column(String(160), nullable=False, default="Fecha histórica")
    duration_days = Column(Integer, nullable=False, default=1)
    travelers = Column(Integer, nullable=False)
    include_accommodation = Column(Boolean, nullable=False, default=False)
    accommodation_preferences = Column(Text, default="")
    special_requirements = Column(Text, default="")
    language = Column(String(20), nullable=False, default="en")
    consent = Column(Boolean, nullable=False, default=False)
    consent_at = Column(DateTime, nullable=True)
    consent_version = Column(String(64), nullable=True)
    status = Column(String(50), default="NEW")
    pipedrive_person_id = Column(Integer, nullable=True)
    integration_sync_status = Column(String(32), nullable=False, default="pending")
    integration_sync_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer")


class TourInquiry(Base):
    __tablename__ = "tour_inquiries"

    id = Column(Integer, primary_key=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(254), nullable=False)
    tour_name = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    language = Column(String(20), nullable=False, default="en")
    consent = Column(Boolean, nullable=False, default=False)
    consent_at = Column(DateTime, nullable=True)
    consent_version = Column(String(64), nullable=True)
    status = Column(String(50), nullable=False, default="NEW")
    created_at = Column(DateTime, default=datetime.utcnow)


class TariffCard(Base):
    __tablename__ = "tariff_cards"
    __table_args__ = (
        CheckConstraint(
            "net_rate >= 0 AND public_rate >= net_rate AND tax_rate >= 0 AND tax_rate <= 1",
            name="ck_tariff_card_rates",
        ),
        CheckConstraint(
            "valid_from IS NULL OR valid_until IS NULL OR valid_from <= valid_until",
            name="ck_tariff_card_validity",
        ),
        CheckConstraint(
            "rate_unit IN ('traveler_day', 'traveler_trip')",
            name="ck_tariff_card_rate_unit",
        ),
    )

    id = Column(Integer, primary_key=True)
    destination = Column(String(150), nullable=False, index=True)
    travel_style = Column(String(100), nullable=False, default="*")
    season_name = Column(String(100), nullable=False)
    rate_unit = Column(String(40), nullable=False, default="traveler_day")
    net_rate = Column(Numeric(14, 2), nullable=False)
    public_rate = Column(Numeric(14, 2), nullable=False)
    tax_rate = Column(Numeric(9, 6), nullable=False)
    currency = Column(String(3), nullable=False, default="USD")
    valid_from = Column(Date, nullable=True)
    valid_until = Column(Date, nullable=True)
    rule_version = Column(String(40), nullable=False)
    is_demo = Column(Boolean, nullable=False, default=True)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Quote(Base):
    __tablename__ = "quotes"

    id = Column(Integer, primary_key=True)
    request_id = Column(Integer, ForeignKey("travel_requests.id"), nullable=False)
    tariff_id = Column(Integer, ForeignKey("tariff_cards.id"), nullable=True)
    base_cost = Column(Numeric(14, 2), nullable=False)
    taxes = Column(Numeric(14, 2), nullable=False)
    margin = Column(Numeric(14, 2), nullable=False)
    total = Column(Numeric(14, 2), nullable=False)
    breakdown = Column(JSON, nullable=False, default=dict)
    rule_version = Column(String(40), nullable=False, default="legacy")
    is_demo = Column(Boolean, nullable=False, default=True)
    status = Column(String(50), default="PENDING_HITL")
    approved_by = Column(String(150), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejected_by = Column(String(150), nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    pipedrive_deal_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    request = relationship("TravelRequest")
    tariff = relationship("TariffCard")


class QuoteAdjustment(Base):
    __tablename__ = "quote_adjustments"

    id = Column(Integer, primary_key=True)
    quote_id = Column(Integer, ForeignKey("quotes.id"), nullable=False)
    changed_by = Column(String(150), nullable=False)
    previous_total = Column(Numeric(14, 2), nullable=False)
    new_total = Column(Numeric(14, 2), nullable=False)
    reason = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    quote = relationship("Quote")


##editado
class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payment_positive_amount"),
        UniqueConstraint("quote_id", name="uq_payments_quote_id"),
        Index(
            "uq_payments_external_transaction_id",
            "external_transaction_id",
            unique=True,
        ),
    )

    id = Column(Integer, primary_key=True)
    quote_id = Column(Integer, ForeignKey("quotes.id"), nullable=False)

    amount = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="CLP")
    charged_amount = Column(Numeric(14, 0), nullable=True)
    charged_currency = Column(String(3), nullable=True)

    exchange_rate = Column(Numeric(18, 6), nullable=True)
    exchange_rate_date = Column(Date, nullable=True)
    exchange_rate_source = Column(String(100), nullable=True)

    order_id = Column(String(200), nullable=True)
    checkout_url = Column(String(1000), nullable=True)

    provider = Column(String(50), nullable=False, default="MERCADOPAGO")
    environment = Column(String(20), nullable=False, default="sandbox")

    preference_id = Column(String(200), nullable=True)
    external_transaction_id = Column(String(200), nullable=True)

    status = Column(String(50), nullable=False, default="PENDING")
    status_detail = Column(String(200), nullable=True)
    payment_method = Column(String(100), nullable=True)

    init_point = Column(String(1000), nullable=True)
    sandbox_init_point = Column(String(1000), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    quote = relationship("Quote")


class IntegrationEvent(Base):
    __tablename__ = "integration_events"

    id = Column(Integer, primary_key=True)
    provider = Column(String(50), nullable=False)
    event_type = Column(String(80), nullable=False)
    status = Column(String(32), nullable=False)
    request_id = Column(Integer, ForeignKey("travel_requests.id"), nullable=True)
    quote_id = Column(Integer, ForeignKey("quotes.id"), nullable=True)
    external_id = Column(String(200), nullable=True)
    message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
