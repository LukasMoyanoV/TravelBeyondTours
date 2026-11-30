import re
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


_DATE_PATTERNS = (
    (re.compile(r"\b\d{4}-\d{2}-\d{2}\b"), "%Y-%m-%d"),
    (re.compile(r"\b\d{2}/\d{2}/\d{4}\b"), "%d/%m/%Y"),
)


def _validate_travel_period(value: str) -> str:
    value = value.strip()
    parsed_dates = []
    for pattern, date_format in _DATE_PATTERNS:
        for match in pattern.finditer(value):
            try:
                parsed_dates.append((match.start(), datetime.strptime(match.group(), date_format).date()))
            except ValueError as exc:
                raise ValueError("La fecha indicada no es válida.") from exc

    parsed_dates = [item[1] for item in sorted(parsed_dates)]
    if len(parsed_dates) > 2:
        raise ValueError("Indica una fecha o un rango de hasta dos fechas.")
    if any(travel_date < date.today() for travel_date in parsed_dates):
        raise ValueError("La fecha de viaje no puede estar en el pasado.")
    if len(parsed_dates) == 2 and parsed_dates[0] > parsed_dates[1]:
        raise ValueError("La fecha inicial debe ser anterior a la fecha final.")
    return value


def _clean_plain_text(value: str) -> str:
    value = re.sub(r"<[^>]*>", " ", value)
    value = "".join(char for char in value if char.isprintable() or char in "\n\t")
    return value.strip()


class JourneyRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=201)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    origin: str = Field(default="", max_length=150)
    country: str = Field(default="", max_length=150)
    language: str = Field(default="en", min_length=2, max_length=20)
    destinations: list[str] = Field(default_factory=list, min_length=1, max_length=8)
    destination: str = Field(default="", max_length=500)
    travel_motives: list[str] = Field(default_factory=list, min_length=1, max_length=10)
    travel_style: str = Field(default="", max_length=500)
    travel_period: str = Field(min_length=3, max_length=160)
    duration_days: int = Field(default=1, ge=1, le=90)
    travelers: int = Field(gt=0, le=30)
    include_accommodation: bool = False
    accommodation_preferences: str = Field(default="", max_length=500)
    message: str = Field(default="", max_length=2000)
    special_requirements: str = Field(default="", max_length=2000)
    consent: bool

    @model_validator(mode="before")
    @classmethod
    def support_legacy_requests(cls, values):
        if not isinstance(values, dict):
            return values
        values = values.copy()
        if not values.get("destinations") and isinstance(values.get("destination"), str):
            values["destinations"] = [
                item.strip()
                for item in values["destination"].split(",")
                if item.strip()
            ]
        if not values.get("destination") and isinstance(values.get("destinations"), list) and all(isinstance(item, str) for item in values["destinations"]):
            values["destination"] = ", ".join(values["destinations"])
        if not values.get("travel_motives") and isinstance(values.get("travel_style"), str):
            values["travel_motives"] = [
                item.strip()
                for item in values["travel_style"].split(",")
                if item.strip()
            ]
        if not values.get("travel_style") and isinstance(values.get("travel_motives"), list) and all(isinstance(item, str) for item in values["travel_motives"]):
            values["travel_style"] = ", ".join(values["travel_motives"])
        if not values.get("first_name") and values.get("name"):
            if not isinstance(values["name"], str) or not values["name"].strip():
                raise ValueError("El nombre no puede estar vacío.")
            names = values["name"].strip().split(maxsplit=1)
            values["first_name"] = names[0]
            values.setdefault("last_name", names[1] if len(names) > 1 else "Guest")
        if not values.get("name") and isinstance(values.get("first_name"), str) and isinstance(values.get("last_name", ""), str):
            values["name"] = " ".join(
                item for item in (values["first_name"], values.get("last_name", ""))
                if item
            )
        if not values.get("origin") and values.get("country"):
            values["origin"] = values["country"]
        if not values.get("message") and values.get("special_requirements"):
            values["message"] = values["special_requirements"]
        return values

    @field_validator("travel_period")
    @classmethod
    def validate_travel_period(cls, value: str) -> str:
        return _validate_travel_period(value)

    @field_validator("message", "special_requirements", "accommodation_preferences")
    @classmethod
    def clean_free_text(cls, value: str) -> str:
        return _clean_plain_text(value)

    @field_validator(
        "name",
        "first_name",
        "last_name",
        "origin",
        "country",
        "destination",
        "travel_style",
        "language",
    )
    @classmethod
    def trim_text_fields(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if value is not None else None

    @field_validator("destinations", "travel_motives")
    @classmethod
    def trim_list_fields(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values if item.strip()]
        if not cleaned or len(cleaned) != len(values):
            raise ValueError("Selecciona opciones no vacías.")
        if any(len(item) > 150 for item in cleaned) or len(", ".join(cleaned)) > 500:
            raise ValueError("Las opciones exceden la longitud permitida.")
        if len(cleaned) != len({item.casefold() for item in cleaned}):
            raise ValueError("No repitas opciones.")
        return cleaned

    @model_validator(mode="after")
    def validate_destination_selection(self):
        if not self.first_name or not self.last_name:
            raise ValueError("El nombre y apellido son obligatorios.")
        if len(str(self.email)) > 254:
            raise ValueError("El correo supera 254 caracteres.")
        self.name = f"{self.first_name} {self.last_name}"
        self.destination = ", ".join(self.destinations)
        self.travel_style = ", ".join(self.travel_motives)
        parsed = []
        for pattern, date_format in _DATE_PATTERNS:
            for match in pattern.finditer(self.travel_period):
                parsed.append((match.start(), datetime.strptime(match.group(), date_format).date()))
        parsed.sort()
        if len(parsed) == 2:
            window_days = (parsed[1][1] - parsed[0][1]).days + 1
            if self.duration_days > window_days:
                raise ValueError("La duración supera el rango de fechas.")
        if not self.include_accommodation:
            self.accommodation_preferences = ""
        unsure_options = {"i'm not sure yet", "not sure yet"}
        selected = {destination.casefold() for destination in self.destinations}
        if selected.intersection(unsure_options) and len(selected) > 1:
            raise ValueError("La opción de destino flexible no se combina con otras.")
        return self

    @field_validator("consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Debes aceptar el tratamiento de datos para continuar.")
        return value


class TourInquiryRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    tour_name: str = Field(min_length=1, max_length=150)
    message: str = Field(min_length=1, max_length=2000)
    language: str = Field(default="en", min_length=2, max_length=20)
    consent: bool

    @field_validator("email")
    @classmethod
    def validate_email_length(cls, value):
        if len(str(value)) > 254:
            raise ValueError("El correo supera 254 caracteres.")
        return value

    @field_validator("first_name", "last_name", "tour_name", "language")
    @classmethod
    def trim_fields(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Este campo no puede estar vacío.")
        return cleaned

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        cleaned = _clean_plain_text(value)
        if not cleaned:
            raise ValueError("El mensaje no puede estar vacío.")
        return cleaned

    @field_validator("consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Debes aceptar el tratamiento de datos para continuar.")
        return value


class ApprovalRequest(BaseModel):
    approved: bool
    rejection_reason: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("rejection_reason")
    @classmethod
    def clean_rejection_reason(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return _clean_plain_text(value)

    @model_validator(mode="after")
    def require_rejection_reason(self):
        if not self.approved and not self.rejection_reason:
            raise ValueError("El motivo del rechazo es obligatorio.")
        return self


class QuotePriceUpdate(BaseModel):
    total: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=2,
        allow_inf_nan=False,
    )
    reason: str = Field(min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        cleaned = _clean_plain_text(value)
        if len(cleaned) < 3:
            raise ValueError("El motivo debe tener al menos 3 caracteres.")
        return cleaned


class OperatorLogin(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=256)


class PaymentRequest(BaseModel):
    quote_id: int = Field(gt=0)
    amount: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=2,
        allow_inf_nan=False,
    )
