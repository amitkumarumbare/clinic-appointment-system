from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import (
    USERNAME_FIELD,
    normalize_email,
    normalize_required_phone,
    normalize_username,
)


class ReceptionistCreate(BaseModel):
    username: str = USERNAME_FIELD
    email: EmailStr | None = None
    full_name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    phone: str = Field(min_length=1, max_length=32)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_login_name(cls, value: str) -> str:
        return normalize_username(value)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_optional_email(cls, value: object) -> object:
        return normalize_email(value)

    @field_validator("phone")
    @classmethod
    def require_phone(cls, value: str) -> str:
        return normalize_required_phone(value)

    @field_validator("full_name")
    @classmethod
    def reject_blank_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value
