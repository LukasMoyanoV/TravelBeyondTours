"""Protected management extensions. Monetary inputs are whole-trip amounts."""
from decimal import Decimal
from typing import Annotated, Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from sqlalchemy.orm import Session, selectinload
from ..auth import require_operator
from ..database import get_db
from ..exceptions import ConflictError, NotFoundError, BusinessValidationError
from ..integrations import sync_journey_to_pipedrive
from ..models import TravelRequest, Quote, Payment, Tour, Itinerary, IntegrationEvent
from ..money import money, decimal_json

router = APIRouter(dependencies=[Depends(require_operator)])
Amount = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2, allow_inf_nan=False)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]

class ManualQuoteInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    net_amount: Amount
    margin: Amount
    taxes: Amount
    currency: Literal['USD', 'CLP', 'EUR', 'BRL'] = 'USD'
    reason: Reason

    @model_validator(mode='after')
    def validate_total(self):
        total = self.net_amount + self.margin + self.taxes
        if not Decimal('0.01') <= total <= Decimal('999999999999.99'):
            raise ValueError('Total fuera del rango monetario permitido.')
        return self

@router.post('/api/operator/requests/{request_id}/manual-quote', status_code=201)
def create_manual_quote(request_id: int, data: ManualQuoteInput,
                        db: Session = Depends(get_db), username: str = Depends(require_operator)):
    # The request row serializes concurrent creation attempts in PostgreSQL.
    request = db.query(TravelRequest).filter(TravelRequest.id == request_id).with_for_update().first()
    if request is None:
        raise NotFoundError('Solicitud no encontrada.')
    if request.status != 'PENDING_MANUAL_QUOTE' or db.query(Quote.id).filter(Quote.request_id == request_id).first():
        raise ConflictError('La solicitud ya tiene cotización o no está pendiente de revisión manual.')
    if not request.consent:
        raise BusinessValidationError('La solicitud no registra consentimiento.')
    net, margin, taxes = map(money, (data.net_amount, data.margin, data.taxes))
    public_amount = money(net + margin)
    total = money(public_amount + taxes)
    breakdown = decimal_json({
        'currency': data.currency, 'net_amount': net, 'public_amount': public_amount,
        'margin': margin, 'taxes': taxes, 'total': total, 'season': 'Manual',
        'destination_tariffs': [], 'rule_version': 'manual-v1', 'is_demo': True,
        'manual_reason': data.reason, 'manual_created_by': username,
        'duration_days': request.duration_days, 'travelers': request.travelers,
        'destinations': request.destinations, 'travel_period': request.travel_period,
        'accommodation_requested': request.include_accommodation,
        'accommodation_included_in_estimate': False,
    })
    quote = Quote(request_id=request.id, tariff_id=None, base_cost=net, margin=margin,
                  taxes=taxes, total=total, breakdown=breakdown, rule_version='manual-v1',
                  is_demo=True, status='PENDING_HITL')
    request.status = 'QUOTE_PENDING_HITL'
    request.integration_sync_status = 'pending'
    db.add(quote)
    db.flush()
    db.add(IntegrationEvent(provider='operator', event_type='manual_quote_created', status='succeeded',
                            request_id=request.id, quote_id=quote.id,
                            message=f'Cotización DEMO creada por {username}: {data.reason}'))
    db.commit()
    db.refresh(quote)
    synced = sync_journey_to_pipedrive(db, request, quote)
    return {'quote_id': quote.id, 'request_id': request.id, 'status': quote.status,
            'total': decimal_json(total), 'currency': data.currency, 'is_demo': True,
            'pipedrive_sync': 'synced' if synced else 'pending_retry'}

@router.get('/api/operator/payments')
def list_payments(db: Session = Depends(get_db)):
    rows = db.query(Payment).order_by(Payment.id.desc()).all()
    return [{'payment_id': p.id, 'quote_id': p.quote_id, 'amount': decimal_json(p.amount),
             'status': p.status, 'provider': p.provider, 'created_at': p.created_at} for p in rows]

class LocalizedTour(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Short
    description: Description = ''

class DayInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    day: int = Field(ge=1, le=90)
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    description: Description = ''

class TourInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Short
    destination: Literal['Santiago', 'Valparaíso', 'Wine Country', 'Andes Mountains', 'Patagonia',
                         'Argentina', 'Rio de Janeiro', 'Atacama', 'Torres del Paine', 'Chiloé', 'Uyuni', 'Cusco', 'Iguazú']
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    description: Description = ''
    duration_days: int = Field(ge=1, le=90)
    is_active: bool = True
    translations: dict[Literal['en', 'pt', 'es'], LocalizedTour] = Field(default_factory=dict)
    itinerary: list[DayInput] = Field(default_factory=list, max_length=90)

    @model_validator(mode='after')
    def validate_days(self):
        days = [item.day for item in self.itinerary]
        if len(set(days)) != len(days) or any(day > self.duration_days for day in days):
            raise ValueError('Los días deben ser únicos y no superar la duración del tour.')
        return self

def tour_dict(tour):
    return {'id': tour.id, 'name': tour.name, 'destination': tour.destination,
            'category': tour.category, 'description': tour.description or '',
            'duration_days': tour.duration_days, 'is_active': tour.is_active,
            'translations': tour.translations or {},
            'itinerary': [{'day': i.day_number, 'title': i.title, 'description': i.description or ''}
                          for i in sorted(tour.itineraries, key=lambda x: x.day_number)]}

@router.get('/api/operator/catalog')
def list_catalog(db: Session = Depends(get_db)):
    return [tour_dict(t) for t in db.query(Tour).options(selectinload(Tour.itineraries)).order_by(Tour.id).all()]

def apply_tour(tour, data):
    tour.name = data.name
    tour.destination = data.destination
    tour.category = data.category
    tour.description = data.description
    tour.duration_days = data.duration_days
    tour.is_active = data.is_active
    tour.translations = {lang: value.model_dump() for lang, value in data.translations.items()}
    # Replace itinerary only from the complete, validated editor payload.
    tour.itineraries = [Itinerary(day_number=i.day, title=i.title, description=i.description) for i in data.itinerary]

@router.post('/api/operator/catalog', status_code=201)
def create_tour(data: TourInput, db: Session = Depends(get_db)):
    # The historical base_price column is not the tariff engine's price.
    tour = Tour(base_price=Decimal('0.00'), image_url='')
    apply_tour(tour, data)
    db.add(tour)
    db.commit()
    db.refresh(tour)
    return tour_dict(tour)

@router.patch('/api/operator/catalog/{tour_id}')
def update_tour(tour_id: int, data: TourInput, db: Session = Depends(get_db)):
    tour = db.query(Tour).filter(Tour.id == tour_id).with_for_update().first()
    if tour is None:
        raise NotFoundError('Tour no encontrado.')
    apply_tour(tour, data)
    db.commit()
    db.refresh(tour)
    return tour_dict(tour)
