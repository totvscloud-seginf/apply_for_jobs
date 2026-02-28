from __future__ import annotations

from app.config import settings
from app.factories import repository_factory
import app.repository as repository
from app.repositories.sqlite_repository import SQLiteSecretRepository


def test_repository_routes_to_sqlite(monkeypatch) -> None:
    object.__setattr__(settings, "storage_backend", "sqlite")
    monkeypatch.setattr(repository.time, "time", lambda: 1000)

    sqlite_repo = SQLiteSecretRepository()
    monkeypatch.setattr(sqlite_repo, "create_secret", lambda *args: 123)
    monkeypatch.setattr(repository_factory, "get_secret_repository", lambda: sqlite_repo)

    result = repository.create_secret("t", "c", 1, 60, 0, 0)
    assert result == 123


def test_repository_skips_cleanup_on_dynamodb(monkeypatch) -> None:
    class DynamoRepoStub:
        @staticmethod
        def cleanup_expired(_now: int) -> int:
            return 0

    monkeypatch.setattr(repository_factory, "get_secret_repository", lambda: DynamoRepoStub())

    result = repository.cleanup_expired()
    assert result == 0
