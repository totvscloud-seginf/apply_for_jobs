from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class PasswordGenerationOptions(BaseModel):
    length: int = Field(default=16, ge=8, le=100)
    include_uppercase: bool = True
    include_lowercase: bool = True
    include_digits: bool = True
    include_symbols: bool = True


class CreateSecretRequest(BaseModel):
    password: str | None = Field(default=None, min_length=1, max_length=100)
    generate: PasswordGenerationOptions | None = None
    max_views: int = Field(ge=1, le=50)
    ttl_seconds: int | None = Field(default=None, ge=60, le=60 * 60 * 24 * 365)
    ttl_days: int | None = Field(default=None, ge=0, le=365)
    ttl_extra_hours: int | None = Field(default=None, ge=0, le=23)

    @model_validator(mode="after")
    def validate_password_source(self) -> "CreateSecretRequest":
        if self.password is None and self.generate is None:
            raise ValueError("Provide 'password' or 'generate' options.")

        max_ttl = 60 * 60 * 24 * 365
        has_split_ttl = self.ttl_days is not None or self.ttl_extra_hours is not None

        if self.ttl_seconds is None and not has_split_ttl:
            raise ValueError("Provide 'ttl_seconds' or 'ttl_days' + 'ttl_extra_hours'.")

        if has_split_ttl:
            days = self.ttl_days or 0
            extra_hours = self.ttl_extra_hours or 0
            split_total = (days * 24 * 3600) + (extra_hours * 3600)

            if split_total < 60:
                raise ValueError("TTL must be at least 60 seconds.")
            if split_total > max_ttl:
                raise ValueError("TTL cannot exceed 365 days.")

            if self.ttl_seconds is not None and self.ttl_seconds != split_total:
                raise ValueError("'ttl_seconds' must match 'ttl_days' + 'ttl_extra_hours'.")

            self.ttl_seconds = split_total
            self.ttl_days = days
            self.ttl_extra_hours = extra_hours
            return self

        if self.ttl_seconds is None:
            raise ValueError("Provide a valid TTL.")
        days = self.ttl_seconds // (24 * 3600)
        remaining_seconds = self.ttl_seconds - (days * 24 * 3600)
        extra_hours = remaining_seconds // 3600
        self.ttl_days = days
        self.ttl_extra_hours = extra_hours
        return self


class CreateSecretResponse(BaseModel):
    token: str
    url: str
    expires_at: datetime
    max_views: int


class RevealSecretResponse(BaseModel):
    password: str
    expires_at: datetime
    views_remaining: int


class RevokeSecretResponse(BaseModel):
    revoked: bool
    detail: str
