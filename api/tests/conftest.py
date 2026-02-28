from __future__ import annotations

import pytest

from app.config import settings
from app.factories.repository_factory import reset_repository_factory
import app.security as security_module


@pytest.fixture(autouse=True)
def isolate_settings_state() -> None:
    snapshot = {
        "storage_backend": settings.storage_backend,
        "encryption_key": settings.encryption_key,
        "encryption_key_ssm_param": settings.encryption_key_ssm_param,
        "app_base_url": settings.app_base_url,
        "db_path": settings.db_path,
        "cors_allowed_origins": list(settings.cors_allowed_origins),
    }
    reset_repository_factory()
    try:
        yield
    finally:
        object.__setattr__(settings, "storage_backend", snapshot["storage_backend"])
        object.__setattr__(settings, "encryption_key", snapshot["encryption_key"])
        object.__setattr__(settings, "encryption_key_ssm_param", snapshot["encryption_key_ssm_param"])
        object.__setattr__(settings, "app_base_url", snapshot["app_base_url"])
        object.__setattr__(settings, "db_path", snapshot["db_path"])
        object.__setattr__(settings, "cors_allowed_origins", snapshot["cors_allowed_origins"])
        security_module._cipher.cache_clear()
        reset_repository_factory()
