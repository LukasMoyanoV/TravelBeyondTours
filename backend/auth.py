import base64
import binascii
import hashlib
import hmac
import json
import os
import time
from typing import Optional

from fastapi import HTTPException, Request

SESSION_COOKIE = "operator_session"
SESSION_MAX_AGE_SECONDS = 8 * 60 * 60


def _session_secret() -> str:
    return os.getenv("OPERATOR_SESSION_SECRET", "")


def credentials_configured() -> bool:
    return all(
        os.getenv(key)
        for key in ("OPERATOR_USERNAME", "OPERATOR_PASSWORD", "OPERATOR_SESSION_SECRET")
    ) and len(_session_secret()) >= 32


def authenticate_operator(username: str, password: str) -> bool:
    expected_username = os.getenv("OPERATOR_USERNAME", "")
    expected_password = os.getenv("OPERATOR_PASSWORD", "")
    username_matches = hmac.compare_digest(username, expected_username or "not-configured")
    password_matches = hmac.compare_digest(password, expected_password or "not-configured")
    return credentials_configured() and username_matches and password_matches


def create_session(username: str) -> str:
    payload = json.dumps(
        {"sub": username, "exp": int(time.time()) + SESSION_MAX_AGE_SECONDS},
        separators=(",", ":"),
    ).encode("utf-8")
    encoded = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    signature = hmac.new(
        _session_secret().encode("utf-8"),
        encoded.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{encoded}.{signature}"


def verify_session(token: str) -> Optional[str]:
    try:
        encoded, supplied_signature = token.rsplit(".", 1)
        expected_signature = hmac.new(
            _session_secret().encode("utf-8"),
            encoded.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(supplied_signature, expected_signature):
            return None
        payload = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        session = json.loads(payload)
        if not isinstance(session.get("sub"), str) or session["exp"] < time.time():
            return None
        return session["sub"]
    except (binascii.Error, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return None


def require_operator(request: Request) -> str:
    if not credentials_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "La autenticación de operador no está configurada. "
                "Define OPERATOR_USERNAME, OPERATOR_PASSWORD y una "
                "OPERATOR_SESSION_SECRET de al menos 32 caracteres en .env."
            ),
        )
    token = request.cookies.get(SESSION_COOKIE, "")
    username = verify_session(token) if token else None
    configured_username = os.getenv("OPERATOR_USERNAME", "")
    if not username or not hmac.compare_digest(username, configured_username):
        raise HTTPException(status_code=401, detail="Inicia sesión como operador.")
    return username


def allowed_origins() -> list[str]:
    configured = os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:8000,http://localhost:8000",
    )
    origins = [origin.strip().rstrip("/") for origin in configured.split(",") if origin.strip()]
    if not origins or "*" in origins:
        raise RuntimeError("CORS_ORIGINS debe enumerar orígenes propios, sin comodines.")
    return origins
