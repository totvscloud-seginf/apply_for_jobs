from sqlmodel import SQLModel, Field
from pydantic import field_validator
from datetime import datetime, timedelta, timezone
from utils import encrypt
import secrets, os

secret_key = os.getenv("SECRET_KEY")

class ExpirableBase(SQLModel):
    expire_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(hours=24),
        description="Expiration date (minimum 1 day, maximum 7 days)"
    )
    views_left: int = Field(default=1, ge=1, le=5)

    @field_validator("expire_at")
    def validate_expire_at(cls, expire_at: datetime):
        now = datetime.now(timezone.utc)
        
        if expire_at.tzinfo is None:
            expire_at = expire_at.replace(tzinfo=timezone.utc)
        
        expire_at_utc = expire_at.astimezone(timezone.utc)
        
        min_expire = now + timedelta(hours=24)
        max_expire = now + timedelta(days=7)
        
        if expire_at_utc < min_expire:
            raise ValueError(f"Expiration date must be at least +23 hours from now. Current: {now}, Provided: {expire_at_utc}")
        if expire_at_utc > max_expire:
            raise ValueError(f"Expiration date cannot be greater than +7 days from now. Current: {now}, Provided: {expire_at_utc}")
        
        return expire_at_utc

class PasswordBase(ExpirableBase):
    password: str = Field(min_length=4, max_length=128)

class Password(PasswordBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    token_url: str = Field(
        default_factory=lambda: encrypt.encrypt_data(secret_key, secrets.token_urlsafe(32)),
        index=True,
        unique=True,
        min_length=32,
        max_length=32
    )

class PasswordGen(ExpirableBase):
    size: int = Field(default=16, ge=4, le=128)
    numbers: bool = Field(default=True)
    special_char: bool = Field(default=True)