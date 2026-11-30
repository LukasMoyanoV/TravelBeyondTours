from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import (
    SESSION_COOKIE,
    SESSION_MAX_AGE_SECONDS,
    allowed_origins,
    authenticate_operator,
    create_session,
    credentials_configured,
    require_operator,
)
from .database import get_db
from .integrations import (
    google_maps_status,
    pipedrive_status,
    stripe_status,
    sync_journey_to_pipedrive,
    sync_quote_status_to_pipedrive,
    whatsapp_status,
)
from fastapi.responses import JSONResponse

from .exceptions import (
    DomainError,
    NotFoundError,
    ConflictError,
    BusinessValidationError,
)

from .migrations import migrate_database
from .money import decimal_json, money
from .models import (
    Customer,
    IntegrationEvent,
    Itinerary,
    Payment,
    Quote,
    QuoteAdjustment,
    TariffCard,
    Tour,
    TourInquiry,
    TravelRequest,
)
from .schemas import (
    ApprovalRequest,
    JourneyRequest,
    OperatorLogin,
    PaymentRequest,
    QuotePriceUpdate,
    TourInquiryRequest,
)
from .services import NoTariffAvailable, calculate_quote

from .routers.public import router as public_router

from .routers.journeys import router as journeys_router

from .routers.operator import router as operator_router

from .routers.payments import router as payments_router



@asynccontextmanager
async def lifespan(_: FastAPI):
    migrate_database()
    yield


app = FastAPI(
    title="Travel Beyond Tours API",
    version="2.0.0",
    description="API modular para Design My Journey y gestión HITL.",
    lifespan=lifespan,
)

@app.exception_handler(DomainError)
async def handle_domain_error(
    request: Request,
    exc: DomainError,
):
    status_codes = {
        NotFoundError: 404,
        ConflictError: 409,
        BusinessValidationError: 422,
    }

    status_code = status_codes.get(type(exc), 500)

    detail = (
        str(exc)
        if status_code != 500
        else "Error interno del servidor."
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": detail},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def enforce_operator_origin(request: Request, call_next):
    if request.url.path.startswith("/api/operator/") and request.method in {
        "POST",
        "PATCH",
        "DELETE",
    }:
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") not in allowed_origins():
            return Response(status_code=403, content="Origen no permitido.")
    return await call_next(request)


















































frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.include_router(public_router)

app.include_router(journeys_router)

app.include_router(operator_router)

app.include_router(payments_router)

app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
