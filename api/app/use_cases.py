from __future__ import annotations

import secrets
from dataclasses import dataclass

from app.password_generator import generate_password
from app.repository import consume_secret, create_secret, revoke_secret
from app.schemas import CreateSecretRequest
from app.security import decrypt_secret, encrypt_secret


class SecretGenerationError(Exception):
    pass


class SecretUnavailableError(Exception):
    pass


class SecretDecryptError(Exception):
    pass


class SecretRevokeError(Exception):
    pass


@dataclass(frozen=True)
class CreatedSecret:
    token: str
    expires_at_epoch: int
    max_views: int


@dataclass(frozen=True)
class RevealedSecret:
    password: str
    expires_at_epoch: int
    views_remaining: int


def create_secret_use_case(payload: CreateSecretRequest) -> CreatedSecret:
    if payload.password is not None:
        plain_password = payload.password
    elif payload.generate is not None:
        try:
            plain_password = generate_password(
                length=payload.generate.length,
                include_uppercase=payload.generate.include_uppercase,
                include_lowercase=payload.generate.include_lowercase,
                include_digits=payload.generate.include_digits,
                include_symbols=payload.generate.include_symbols,
            )
        except ValueError as exc:
            raise SecretGenerationError(str(exc)) from exc
    else:
        raise SecretGenerationError("Provide 'password' or 'generate' options.")

    token = secrets.token_urlsafe(24)
    cipher_text = encrypt_secret(plain_password)
    expires_at = create_secret(
        token=token,
        cipher_text=cipher_text,
        max_views=payload.max_views,
        ttl_seconds=payload.ttl_seconds or 60,
        ttl_days=payload.ttl_days or 0,
        ttl_extra_hours=payload.ttl_extra_hours or 0,
    )

    return CreatedSecret(
        token=token,
        expires_at_epoch=expires_at,
        max_views=payload.max_views,
    )


def reveal_secret_use_case(token: str) -> RevealedSecret:
    record = consume_secret(token)
    if record is None:
        raise SecretUnavailableError("Senha indisponível ou expirada.")

    try:
        password = decrypt_secret(record.cipher_text)
    except Exception as exc:
        raise SecretDecryptError("Failed to decrypt secret.") from exc

    return RevealedSecret(
        password=password,
        expires_at_epoch=record.expires_at_epoch,
        views_remaining=max(record.max_views - record.views_used, 0),
    )


def revoke_secret_use_case(token: str) -> None:
    revoked = revoke_secret(token)
    if not revoked:
        raise SecretRevokeError("Senha indisponível ou expirada.")
