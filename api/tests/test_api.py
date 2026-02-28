from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from app.main import app
import app.main as main_module
from app import repository
from app.config import settings
import app.security as security_module
from app.use_cases import CreatedSecret, RevealedSecret


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    state = {"now": 1_700_000_000}
    monkeypatch.setattr(repository.time, "time", lambda: state["now"])
    return state


@pytest.fixture
def client(tmp_path) -> TestClient:
    db_path = tmp_path / "test.db"
    object.__setattr__(settings, "db_path", str(db_path))
    object.__setattr__(settings, "app_base_url", "http://localhost:5173")

    with TestClient(app) as test_client:
        yield test_client


def test_manual_secret_consumes_views_and_expires(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_100
    create_response = client.post(
        "/api/secrets",
        json={
            "password": "MinhaSenha#2026",
            "max_views": 2,
            "ttl_seconds": 3600,
        },
    )
    assert create_response.status_code == 200
    token = create_response.json()["token"]

    first_reveal = client.get(f"/api/secrets/{token}")
    assert first_reveal.status_code == 200
    assert first_reveal.json()["password"] == "MinhaSenha#2026"
    assert first_reveal.json()["views_remaining"] == 1

    second_reveal = client.get(f"/api/secrets/{token}")
    assert second_reveal.status_code == 200
    assert second_reveal.json()["password"] == "MinhaSenha#2026"
    assert second_reveal.json()["views_remaining"] == 0

    third_reveal = client.get(f"/api/secrets/{token}")
    assert third_reveal.status_code == 404


def test_secret_expires_by_time(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_200
    create_response = client.post(
        "/api/secrets",
        json={
            "password": "ExpiraRapido!1",
            "max_views": 3,
            "ttl_seconds": 60,
        },
    )
    assert create_response.status_code == 200
    token = create_response.json()["token"]

    clock["now"] = 1_700_000_261
    expired_response = client.get(f"/api/secrets/{token}")
    assert expired_response.status_code == 404


def test_secret_can_be_revoked(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_210
    create_response = client.post(
        "/api/secrets",
        json={
            "password": "Revogavel#1",
            "max_views": 3,
            "ttl_seconds": 3600,
        },
    )
    assert create_response.status_code == 200
    token = create_response.json()["token"]

    revoke_response = client.delete(f"/api/secrets/{token}")
    assert revoke_response.status_code == 200
    assert revoke_response.json()["revoked"] is True

    reveal_response = client.get(f"/api/secrets/{token}")
    assert reveal_response.status_code == 404


def test_revoke_unavailable_secret_returns_404(client: TestClient) -> None:
    response = client.delete("/api/secrets/token-inexistente")
    assert response.status_code == 404


def test_generated_password_respects_policy(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_300
    create_response = client.post(
        "/api/secrets",
        json={
            "generate": {
                "length": 12,
                "include_uppercase": True,
                "include_lowercase": False,
                "include_digits": True,
                "include_symbols": False,
            },
            "max_views": 1,
            "ttl_seconds": 600,
        },
    )
    assert create_response.status_code == 200
    token = create_response.json()["token"]

    reveal_response = client.get(f"/api/secrets/{token}")
    assert reveal_response.status_code == 200
    password = reveal_response.json()["password"]
    assert len(password) == 12
    assert any(ch.isupper() for ch in password)
    assert any(ch.isdigit() for ch in password)
    assert all(ch.isupper() or ch.isdigit() for ch in password)

    consumed_response = client.get(f"/api/secrets/{token}")
    assert consumed_response.status_code == 404


def test_accepts_ttl_days_and_extra_hours(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_350
    create_response = client.post(
        "/api/secrets",
        json={
            "password": "TTLByDaysAndHours#1",
            "max_views": 2,
            "ttl_days": 1,
            "ttl_extra_hours": 3,
        },
    )
    assert create_response.status_code == 200


def test_invalid_generation_policy_returns_400(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_400
    response = client.post(
        "/api/secrets",
        json={
            "generate": {
                "length": 12,
                "include_uppercase": False,
                "include_lowercase": False,
                "include_digits": False,
                "include_symbols": False,
            },
            "max_views": 2,
            "ttl_seconds": 3600,
        },
    )
    assert response.status_code == 400


def test_missing_password_and_generate_returns_422(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_500
    response = client.post(
        "/api/secrets",
        json={
            "max_views": 2,
            "ttl_seconds": 3600,
        },
    )
    assert response.status_code == 422


def test_password_over_100_chars_returns_422(client: TestClient, clock: dict[str, int]) -> None:
    clock["now"] = 1_700_000_550
    response = client.post(
        "/api/secrets",
        json={
            "password": "x" * 101,
            "max_views": 2,
            "ttl_seconds": 3600,
        },
    )
    assert response.status_code == 422


def test_dynamodb_mode_requires_encryption_key() -> None:
    object.__setattr__(settings, "storage_backend", "dynamodb")
    object.__setattr__(settings, "encryption_key", "")
    object.__setattr__(settings, "encryption_key_ssm_param", "")
    security_module._cipher.cache_clear()

    with pytest.raises(RuntimeError, match="Encryption key is required"):
        security_module.validate_encryption_configuration()


def test_create_endpoint_skips_cleanup_in_dynamodb_mode(client: TestClient, monkeypatch) -> None:
    object.__setattr__(settings, "storage_backend", "dynamodb")
    object.__setattr__(settings, "app_base_url", "http://localhost:5173")

    def fail_cleanup() -> int:
        raise AssertionError("cleanup_expired should not be called in dynamodb mode")

    monkeypatch.setattr(main_module, "cleanup_expired", fail_cleanup)
    monkeypatch.setattr(
        main_module,
        "create_secret_use_case",
        lambda _payload: CreatedSecret(token="tok123", expires_at_epoch=1_700_001_000, max_views=2),
    )

    response = client.post(
        "/api/secrets",
        json={
            "password": "NoCleanup#1",
            "max_views": 2,
            "ttl_seconds": 3600,
        },
    )
    assert response.status_code == 200
    assert response.json()["token"] == "tok123"


def test_reveal_endpoint_skips_cleanup_in_dynamodb_mode(client: TestClient, monkeypatch) -> None:
    object.__setattr__(settings, "storage_backend", "dynamodb")

    def fail_cleanup() -> int:
        raise AssertionError("cleanup_expired should not be called in dynamodb mode")

    monkeypatch.setattr(main_module, "cleanup_expired", fail_cleanup)
    monkeypatch.setattr(
        main_module,
        "reveal_secret_use_case",
        lambda _token: RevealedSecret(password="abc123", expires_at_epoch=1_700_001_500, views_remaining=1),
    )

    response = client.get("/api/secrets/tok456")
    assert response.status_code == 200
    assert response.json()["password"] == "abc123"


def test_revoke_endpoint_skips_cleanup_in_dynamodb_mode(client: TestClient, monkeypatch) -> None:
    object.__setattr__(settings, "storage_backend", "dynamodb")

    def fail_cleanup() -> int:
        raise AssertionError("cleanup_expired should not be called in dynamodb mode")

    monkeypatch.setattr(main_module, "cleanup_expired", fail_cleanup)
    monkeypatch.setattr(main_module, "revoke_secret_use_case", lambda _token: None)

    response = client.delete("/api/secrets/tok789")
    assert response.status_code == 200
    assert response.json()["revoked"] is True
