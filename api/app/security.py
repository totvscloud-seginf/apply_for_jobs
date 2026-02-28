from __future__ import annotations

import base64
import secrets
from functools import lru_cache

from cryptography.fernet import Fernet

from app.config import settings


def _generate_local_key() -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8")


def _read_key_from_ssm(parameter_name: str) -> str:
    import boto3

    client = boto3.client("ssm", region_name=settings.aws_region)
    result = client.get_parameter(Name=parameter_name, WithDecryption=True)
    return result["Parameter"]["Value"]


def _resolve_encryption_key() -> str:
    if settings.encryption_key:
        return settings.encryption_key
    if settings.encryption_key_ssm_param:
        return _read_key_from_ssm(settings.encryption_key_ssm_param)
    if settings.storage_backend == "dynamodb":
        raise RuntimeError(
            "Encryption key is required when STORAGE_BACKEND=dynamodb. "
            "Set SECRET_ENCRYPTION_KEY or SECRET_ENCRYPTION_KEY_SSM_PARAM."
        )
    return _generate_local_key()


@lru_cache(maxsize=1)
def _cipher() -> Fernet:
    return Fernet(_resolve_encryption_key().encode("utf-8"))


def encrypt_secret(secret: str) -> str:
    return _cipher().encrypt(secret.encode("utf-8")).decode("utf-8")


def decrypt_secret(cipher_text: str) -> str:
    return _cipher().decrypt(cipher_text.encode("utf-8")).decode("utf-8")


def validate_encryption_configuration() -> None:
    _cipher()
