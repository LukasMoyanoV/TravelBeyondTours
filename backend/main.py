
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .auth import allowed_origins
from .exceptions import (
    DomainError,
    NotFoundError,
    ConflictError,
    BusinessValidationError,
)
from .migrations import migrate_database

from .routers.public import router as public_router
from .routers.journeys import router as journeys_router
from .routers.operator import router as operator_router
from .routers.payments import router as payments_router

# Inicializacion de la base de datos
@asynccontextmanager
async def lifespan(_: FastAPI):
    migrate_database()
    yield

# Configuracion principal de FastAPI
app = FastAPI(
    title="Travel Beyond Tours API",
    version="2.0.0",
    description="API modular para Design My Journey y gestión HITL.",
    lifespan=lifespan,
)

# Manejo centralizado de excepciones de dominio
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

# Configuracion CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)

# Validacion del origen de solicitudes del operador
@app.middleware("http")
async def enforce_operator_origin(
    request: Request,
    call_next,
):
    if request.url.path.startswith("/api/operator/") and request.method in {
        "POST",
        "PATCH",
        "DELETE",
    }:
        origin = request.headers.get("origin")

        if origin and origin.rstrip("/") not in allowed_origins():
            return Response(
                status_code=403,
                content="Origen no permitido.",
            )

    return await call_next(request)

# Registro de routers
app.include_router(public_router)
app.include_router(journeys_router)
app.include_router(operator_router)
app.include_router(payments_router)

# Montaje del frontend
frontend_dir = (
    Path(__file__).resolve().parent.parent / "frontend"
)

app.mount(
    "/",
    StaticFiles(directory=frontend_dir, html=True),
    name="frontend",
)