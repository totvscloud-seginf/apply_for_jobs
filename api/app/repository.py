from __future__ import annotations

import time

from app.factories.repository_factory import get_secret_repository
from app.repositories.base import SecretRecord


def init_db() -> None:
    get_secret_repository().init_db()


def cleanup_expired() -> int:
    now = int(time.time())
    return get_secret_repository().cleanup_expired(now)


def create_secret(
    token: str,
    cipher_text: str,
    max_views: int,
    ttl_seconds: int,
    ttl_days: int = 0,
    ttl_extra_hours: int = 0,
) -> int:
    now = int(time.time())
    return get_secret_repository().create_secret(
        token, cipher_text, max_views, ttl_seconds, ttl_days, ttl_extra_hours, now
    )


def consume_secret(token: str) -> SecretRecord | None:
    now = int(time.time())
    return get_secret_repository().consume_secret(token, now)


def revoke_secret(token: str) -> bool:
    return get_secret_repository().revoke_secret(token)
