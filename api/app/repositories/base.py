from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class SecretRecord:
    token: str
    cipher_text: str
    max_views: int
    views_used: int
    expires_at_epoch: int


class SecretRepository(Protocol):
    def init_db(self) -> None: ...

    def cleanup_expired(self, now: int) -> int: ...

    def create_secret(
        self,
        token: str,
        cipher_text: str,
        max_views: int,
        ttl_seconds: int,
        ttl_days: int,
        ttl_extra_hours: int,
        now: int,
    ) -> int: ...

    def consume_secret(self, token: str, now: int) -> SecretRecord | None: ...

    def revoke_secret(self, token: str) -> bool: ...
