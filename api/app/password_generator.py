from __future__ import annotations

import secrets
import string


def generate_password(
    length: int,
    include_uppercase: bool,
    include_lowercase: bool,
    include_digits: bool,
    include_symbols: bool,
) -> str:
    pools: list[str] = []

    if include_uppercase:
        pools.append(string.ascii_uppercase)
    if include_lowercase:
        pools.append(string.ascii_lowercase)
    if include_digits:
        pools.append(string.digits)
    if include_symbols:
        pools.append("!@#$%^&*()-_=+[]{};:,.<>?")

    if not pools:
        raise ValueError("At least one character group must be enabled.")

    if length < len(pools):
        raise ValueError("Length must be at least the number of selected groups.")

    password_chars = [secrets.choice(pool) for pool in pools]
    all_chars = "".join(pools)
    password_chars.extend(secrets.choice(all_chars) for _ in range(length - len(password_chars)))
    secrets.SystemRandom().shuffle(password_chars)
    return "".join(password_chars)
