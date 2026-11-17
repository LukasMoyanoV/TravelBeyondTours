import re
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import TariffCard


class NoTariffAvailable(ValueError):
    pass


def _period_dates(travel_period: str):
    tokens = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", travel_period)
    parsed = []
    for token in tokens:
        try:
            parsed.append(datetime.strptime(token, "%Y-%m-%d").date())
        except ValueError:
            continue
    return parsed


def _select_tariff(
    db: Session,
    destination: str,
    styles: list[str],
    travel_period: str,
) -> TariffCard:
    candidates = (
        db.query(TariffCard)
        .filter(
            TariffCard.active.is_(True),
            func.lower(TariffCard.destination) == destination.strip().lower(),
            TariffCard.travel_style.in_([*styles, "*"]),
        )
        .all()
    )
    if not candidates:
        raise NoTariffAvailable(
            f"No hay una tarifa activa para {destination} ({', '.join(styles)})."
        )

    dates = _period_dates(travel_period)
    reference_date = dates[0] if dates else None
    period_lower = travel_period.casefold()

    def is_valid(card: TariffCard) -> bool:
        if reference_date is not None:
            if card.valid_from and reference_date < card.valid_from:
                return False
            if card.valid_until and reference_date > card.valid_until:
                return False
            return True
        if card.valid_from or card.valid_until:
            return False
        return (
            card.season_name.casefold() in period_lower
            or card.season_name.casefold() in {"todo el año", "demo anual"}
        )

    valid = [card for card in candidates if is_valid(card)]
    if not valid:
        raise NoTariffAvailable(
            f"No hay una tarifa vigente para el período indicado ({travel_period})."
        )

    valid.sort(
        key=lambda card: (
            card.travel_style in styles,
            card.valid_from is not None,
            card.valid_from or datetime.min.date(),
        ),
        reverse=True,
    )
    return valid[0]


def calculate_quote(
    db: Session,
    travelers: int,
    style: str,
    destination: str,
    travel_period: str,
    duration_days: int = 1,
    destinations: list[str] | None = None,
    motives: list[str] | None = None,
    include_accommodation: bool = False,
):
    selected_destinations = destinations or [destination]
    selected_styles = motives or [style]
    tariffs = [
        _select_tariff(db, selected_destination, selected_styles, travel_period)
        for selected_destination in selected_destinations
    ]
    currencies = {tariff.currency for tariff in tariffs}
    if len(currencies) != 1:
        raise NoTariffAvailable(
            "Los destinos seleccionados tienen monedas incompatibles."
        )

    daily_net_rate = sum(
        tariff.net_rate
        if tariff.rate_unit == "traveler_day"
        else tariff.net_rate / duration_days
        for tariff in tariffs
    ) / len(tariffs)
    daily_public_rate = sum(
        tariff.public_rate
        if tariff.rate_unit == "traveler_day"
        else tariff.public_rate / duration_days
        for tariff in tariffs
    ) / len(tariffs)
    trip_units = travelers * duration_days
    net_amount = round(daily_net_rate * trip_units, 2)
    public_amount = round(daily_public_rate * trip_units, 2)
    margin = round(public_amount - net_amount, 2)
    tax_rate = sum(tariff.tax_rate for tariff in tariffs) / len(tariffs)
    taxes = round(public_amount * tax_rate, 2)
    total = round(public_amount + taxes, 2)
    rule_versions = sorted({tariff.rule_version for tariff in tariffs})
    rule_version = ",".join(rule_versions)

    breakdown = {
        "currency": tariffs[0].currency,
        "travelers": travelers,
        "duration_days": duration_days,
        "destinations": selected_destinations,
        "destination_allocation": "Duration is split evenly across selected destinations.",
        "destination_tariffs": [
            {
                "destination": tariff.destination,
                "tariff_id": tariff.id,
                "season": tariff.season_name,
                "rate_unit": tariff.rate_unit,
                "net_rate": tariff.net_rate,
                "public_rate": tariff.public_rate,
                "rule_version": tariff.rule_version,
                "is_demo": tariff.is_demo,
            }
            for tariff in tariffs
        ],
        "travel_motives": selected_styles,
        "travel_period": travel_period,
        "season": ", ".join(sorted({tariff.season_name for tariff in tariffs})),
        "net_rate_per_traveler_day": round(daily_net_rate, 2),
        "public_rate_per_traveler_day": round(daily_public_rate, 2),
        "net_amount": net_amount,
        "public_amount": public_amount,
        "margin": margin,
        "tax_rate": tax_rate,
        "taxes": taxes,
        "total": total,
        "rule_version": rule_version,
        "is_demo": any(tariff.is_demo for tariff in tariffs),
        "accommodation_requested": include_accommodation,
        "accommodation_included_in_estimate": False,
    }

    return {
        "tariff_id": tariffs[0].id,
        "base_cost": net_amount,
        "taxes": taxes,
        "margin": margin,
        "total": total,
        "breakdown": breakdown,
        "rule_version": rule_version,
        "is_demo": any(tariff.is_demo for tariff in tariffs),
    }
