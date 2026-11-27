from decimal import Decimal

from sqlalchemy import func

from .database import SessionLocal
from .money import money
from .models import Itinerary, TariffCard, Tour


_TOURS = (
    {
        "name": "Patagonia Austral",
        "destination": "Patagonia",
        "category": "Nature",
        "description": "Paisajes, glaciares y parques del extremo austral.",
        "duration_days": 7,
        "image_url": "https://images.unsplash.com/photo-1531761535209-180857e35e05",
    },
    {
        "name": "Desierto de Atacama",
        "destination": "Atacama",
        "category": "Nature",
        "description": "Desierto, salares y observación de cielos nocturnos.",
        "duration_days": 5,
        "image_url": "https://images.unsplash.com/photo-1519681393784-d120267933ba",
    },
    {
        "name": "Torres del Paine",
        "destination": "Torres del Paine",
        "category": "Adventure",
        "description": "Rutas escénicas y naturaleza en la Patagonia chilena.",
        "duration_days": 8,
        "image_url": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b",
    },
    {
        "name": "Archipiélago de Chiloé",
        "destination": "Chiloé",
        "category": "Culture",
        "description": "Islas, palafitos, iglesias patrimoniales y cocina local.",
        "duration_days": 5,
        "image_url": "",
    },
    {
        "name": "Salar de Uyuni",
        "destination": "Uyuni",
        "category": "Adventure",
        "description": "Altiplano boliviano y paisaje del salar.",
        "duration_days": 4,
        "image_url": "",
    },
    {
        "name": "Cusco y Valle Sagrado",
        "destination": "Cusco",
        "category": "Culture",
        "description": "Patrimonio andino y experiencias culturales en Perú.",
        "duration_days": 6,
        "image_url": "",
    },
    {
        "name": "Cataratas del Iguazú",
        "destination": "Iguazú",
        "category": "Nature",
        "description": "Senderos y vistas de las cataratas entre Argentina y Brasil.",
        "duration_days": 4,
        "image_url": "",
    },
)

_DEMO_NET_RATES = {
    "Santiago": 620.0,
    "Valparaíso": 520.0,
    "Wine Country": 600.0,
    "Andes Mountains": 750.0,
    "Patagonia": 800.0,
    "Atacama": 550.0,
    "Torres del Paine": 900.0,
    "Chiloé": 450.0,
    "Uyuni": 500.0,
    "Cusco": 600.0,
    "Iguazú": 480.0,
    "Argentina": 650.0,
    "Rio de Janeiro": 700.0,
    "Flexible itinerary": 650.0,
}


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        legacy_names = {
            "Patagonia Premium": "Patagonia Austral",
            "Atacama & Stars": "Desierto de Atacama",
            "Torres del Paine Expedition": "Torres del Paine",
        }
        for old_name, new_name in legacy_names.items():
            old_tour = db.query(Tour).filter(Tour.name == old_name).first()
            if old_tour:
                old_tour.name = new_name

        for item in _TOURS:
            tour = (
                db.query(Tour)
                .filter(func.lower(Tour.destination) == item["destination"].lower())
                .first()
            )
            net_rate = _DEMO_NET_RATES[item["destination"]]
            public_rate = money(
                Decimal(str(net_rate)) * Decimal("1.25")
            )
            if not tour:
                tour = Tour(base_price=public_rate, **item)
                db.add(tour)
                db.flush()
            else:
                tour.name = item["name"]
                tour.category = item["category"]
                tour.description = item["description"]
                tour.duration_days = item["duration_days"]
                tour.image_url = item["image_url"]
                tour.base_price = public_rate

            existing_itinerary = (
                db.query(Itinerary).filter(Itinerary.tour_id == tour.id).count()
            )
            if not existing_itinerary:
                db.add_all(
                    [
                        Itinerary(
                            tour_id=tour.id,
                            day_number=day,
                            title=f"Día {day}: {tour.destination}",
                            description=(
                                "Actividad de ejemplo; confirmar disponibilidad "
                                "y detalles con el operador."
                            ),
                        )
                        for day in range(1, tour.duration_days + 1)
                    ]
                )

        for destination, net_rate in _DEMO_NET_RATES.items():
            tariff = (
                db.query(TariffCard)
                .filter(
                    func.lower(TariffCard.destination) == destination.lower(),
                    TariffCard.travel_style == "*",
                    TariffCard.season_name == "Demo anual",
                    TariffCard.rule_version == "demo-1",
                )
                .first()
            )
            tariff_values = {
                "net_rate": Decimal(str(net_rate)),
                "public_rate": money(
                    Decimal(str(net_rate)) * Decimal("1.25")
                ),
                "tax_rate": Decimal("0.19"),
                "currency": "USD",
                "rule_version": "demo-1",
                "rate_unit": "traveler_day",
                "is_demo": True,
                "active": True,
            }
            if tariff:
                for key, value in tariff_values.items():
                    setattr(tariff, key, value)
            else:
                db.add(
                    TariffCard(
                        destination=destination,
                        travel_style="*",
                        season_name="Demo anual",
                        **tariff_values,
                    )
                )

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
    print("Catálogo y tarifas DEMO cargados. Reemplázalos antes de cotizar clientes.")
