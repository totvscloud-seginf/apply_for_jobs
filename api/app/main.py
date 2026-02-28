from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

from app.config import settings
from app.logging_config import configure_logging
from app.repository import cleanup_expired, init_db
from app.schemas import CreateSecretRequest, CreateSecretResponse, RevealSecretResponse, RevokeSecretResponse
from app.security import validate_encryption_configuration
from app.use_cases import (
    SecretDecryptError,
    SecretGenerationError,
    SecretRevokeError,
    SecretUnavailableError,
    create_secret_use_case,
    reveal_secret_use_case,
    revoke_secret_use_case,
)

logger = logging.getLogger(__name__)
app = FastAPI(title="Secure Password Share API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    configure_logging()
    init_db()
    validate_encryption_configuration()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/secrets", response_model=CreateSecretResponse)
def create_secret_link(payload: CreateSecretRequest) -> CreateSecretResponse:
    if settings.storage_backend != "dynamodb":
        cleanup_expired()
    try:
        result = create_secret_use_case(payload)
    except SecretGenerationError as exc:
        logger.exception("Failed to generate/create secret")
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return CreateSecretResponse(
        token=result.token,
        url=f"{settings.app_base_url.rstrip('/')}/view/{result.token}",
        expires_at=datetime.fromtimestamp(result.expires_at_epoch, tz=timezone.utc),
        max_views=result.max_views,
    )


@app.get("/api/secrets/{token}", response_model=RevealSecretResponse)
def reveal_secret(token: str) -> RevealSecretResponse:
    if settings.storage_backend != "dynamodb":
        cleanup_expired()
    try:
        result = reveal_secret_use_case(token)
    except SecretUnavailableError as exc:
        logger.warning("Secret unavailable or expired for token=%s", token)
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SecretDecryptError as exc:
        logger.exception("Failed to decrypt secret for token=%s", token)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return RevealSecretResponse(
        password=result.password,
        expires_at=datetime.fromtimestamp(result.expires_at_epoch, tz=timezone.utc),
        views_remaining=result.views_remaining,
    )


@app.delete("/api/secrets/{token}", response_model=RevokeSecretResponse)
def revoke_secret(token: str) -> RevokeSecretResponse:
    if settings.storage_backend != "dynamodb":
        cleanup_expired()
    try:
        revoke_secret_use_case(token)
    except SecretRevokeError as exc:
        logger.warning("Revoke failed for unavailable token=%s", token)
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return RevokeSecretResponse(revoked=True, detail="Senha revogada com sucesso.")


handler = Mangum(app)
