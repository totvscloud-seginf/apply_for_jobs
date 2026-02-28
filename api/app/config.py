from __future__ import annotations

import os
from dataclasses import dataclass


def _parse_cors_origins(raw_value: str | None) -> list[str]:
    if not raw_value:
        return ["http://localhost:5173"]
    return [origin.strip() for origin in raw_value.split(",") if origin.strip()]


@dataclass(frozen=True)
class Settings:
    app_base_url: str
    api_host: str
    api_port: int
    db_path: str
    storage_backend: str
    secrets_table: str
    aws_region: str
    encryption_key: str
    encryption_key_ssm_param: str
    cors_allowed_origins: list[str]
    log_level: str


settings = Settings(
    app_base_url=os.getenv("APP_BASE_URL", "http://localhost:5173"),
    api_host=os.getenv("API_HOST", "0.0.0.0"),
    api_port=int(os.getenv("API_PORT", "8000")),
    db_path=os.getenv("DATABASE_PATH", "./secrets.db"),
    storage_backend=os.getenv("STORAGE_BACKEND", "sqlite").lower(),
    secrets_table=os.getenv("SECRETS_TABLE", "secure-password-secrets"),
    aws_region=os.getenv("AWS_REGION", "us-east-1"),
    encryption_key=os.getenv("SECRET_ENCRYPTION_KEY", ""),
    encryption_key_ssm_param=os.getenv("SECRET_ENCRYPTION_KEY_SSM_PARAM", ""),
    cors_allowed_origins=_parse_cors_origins(os.getenv("CORS_ALLOWED_ORIGINS")),
    log_level=os.getenv("LOG_LEVEL", "INFO"),
)
