from __future__ import annotations

from functools import lru_cache

from app.config import settings
from app.repositories.base import SecretRepository
from app.repositories.dynamodb_repository import DynamoDBSecretRepository
from app.repositories.sqlite_repository import SQLiteSecretRepository


@lru_cache(maxsize=1)
def get_secret_repository() -> SecretRepository:
    if settings.storage_backend == "dynamodb":
        return DynamoDBSecretRepository()
    return SQLiteSecretRepository()


def reset_repository_factory() -> None:
    get_secret_repository.cache_clear()
