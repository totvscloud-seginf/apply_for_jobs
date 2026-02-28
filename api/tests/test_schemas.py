from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import CreateSecretRequest


def test_schema_converts_ttl_seconds_to_days_and_hours() -> None:
    payload = CreateSecretRequest(password="abc", max_views=2, ttl_seconds=90000)
    assert payload.ttl_days == 1
    assert payload.ttl_extra_hours == 1


def test_schema_rejects_conflicting_ttl_inputs() -> None:
    with pytest.raises(ValidationError):
        CreateSecretRequest(
            password="abc",
            max_views=2,
            ttl_seconds=3600,
            ttl_days=1,
            ttl_extra_hours=0,
        )


def test_schema_rejects_ttl_over_limit() -> None:
    with pytest.raises(ValidationError):
        CreateSecretRequest(password="abc", max_views=2, ttl_days=366, ttl_extra_hours=0)


def test_schema_rejects_password_over_100_chars() -> None:
    with pytest.raises(ValidationError):
        CreateSecretRequest(password="a" * 101, max_views=2, ttl_seconds=3600)
