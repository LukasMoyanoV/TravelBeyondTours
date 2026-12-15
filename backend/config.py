import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(
    dotenv_path=PROJECT_ROOT / ".env",
    override=False,
)

##editado
DEFAULTS = {
    "APP_ENV": "development",
    "DATABASE_URL": "",
    "PRIVACY_NOTICE_VERSION": "provisional-2026-11",

    "OPERATOR_USERNAME": "",
    "OPERATOR_PASSWORD": "",
    "OPERATOR_SESSION_SECRET": "",

    "CORS_ORIGINS": (
        "http://127.0.0.1:8000,"
        "http://localhost:8000"
    ),

    "GOOGLE_MAPS_API_KEY": "",
    "STRIPE_SECRET_KEY": "",
    "MERCADOPAGO_ACCESS_TOKEN": "",
    "MERCADOPAGO_WEBHOOK_SECRET": "",
    "PUBLIC_BASE_URL": "http://localhost:8000",

    "PIPEDRIVE_API_TOKEN": "",
    "PIPEDRIVE_API_BASE_URL": "",
    "PIPEDRIVE_SOURCE_LABEL_ID": "",
    "PIPEDRIVE_NEW_STAGE_ID": "",
    "PIPEDRIVE_APPROVED_STAGE_ID": "",

    "WHATSAPP_PHONE_NUMBER": "",

    "BREVO_API_KEY": "",
    "BREVO_SENDER_EMAIL": "",
    "BREVO_SENDER_NAME": "TravelBeyondTours",
}


def get_setting(name: str) -> str:

    if name not in DEFAULTS:
        raise KeyError(
            f"Configuracion desconocida: {name}"
        )

    return os.getenv(name, DEFAULTS[name])


def get_database_url() -> str:

    value = get_setting("DATABASE_URL").strip()

    if not value:
        raise RuntimeError(
            "DATABASE_URL no esta configurada. "
            "Define la conexion en .env o PowerShell."
        )

    if value.startswith("postgres://"):
        value = value.replace("postgres://", "postgresql+psycopg://", 1)
    elif value.startswith("postgresql://") and "+psycopg" not in value:
        value = value.replace("postgresql://", "postgresql+psycopg://", 1)

    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise RuntimeError(
            "DATABASE_URL tiene un formato invalido."
        ) from None

    if url.get_backend_name() not in (
        "postgresql",
        "sqlite",
    ):
        raise RuntimeError(
            "Motor de base de datos no compatible."
        )

    return value