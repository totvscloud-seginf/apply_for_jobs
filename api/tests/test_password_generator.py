from __future__ import annotations

import pytest

from app.password_generator import generate_password


def test_generate_password_rejects_no_pools() -> None:
    with pytest.raises(ValueError, match="At least one"):
        generate_password(12, False, False, False, False)


def test_generate_password_rejects_short_length() -> None:
    with pytest.raises(ValueError, match="Length must"):
        generate_password(1, True, True, False, False)


def test_generate_password_contains_required_char_groups() -> None:
    result = generate_password(16, True, False, True, False)
    assert len(result) == 16
    assert any(ch.isupper() for ch in result)
    assert any(ch.isdigit() for ch in result)
    assert all(ch.isupper() or ch.isdigit() for ch in result)
