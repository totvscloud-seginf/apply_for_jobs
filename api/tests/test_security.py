from __future__ import annotations

import pytest

from app.config import settings
import app.security as security_module


def test_security_encrypt_decrypt_roundtrip(monkeypatch: pytest.MonkeyPatch) -> None:
    object.__setattr__(settings, "storage_backend", "sqlite")
    object.__setattr__(settings, "encryption_key", "")
    object.__setattr__(settings, "encryption_key_ssm_param", "")
    security_module._cipher.cache_clear()

    cipher_text = security_module.encrypt_secret("senha123")
    plain = security_module.decrypt_secret(cipher_text)
    assert plain == "senha123"


def test_security_requires_key_in_dynamodb() -> None:
    object.__setattr__(settings, "storage_backend", "dynamodb")
    object.__setattr__(settings, "encryption_key", "")
    object.__setattr__(settings, "encryption_key_ssm_param", "")
    security_module._cipher.cache_clear()

    with pytest.raises(RuntimeError, match="Encryption key is required"):
        security_module.validate_encryption_configuration()
