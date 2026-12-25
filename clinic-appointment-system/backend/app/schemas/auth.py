from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user import UserRole
from app.schemas.common import normalize_required_phone
from app.schemas.directory import PatientCreate


class LoginRequest(BaseModel):
    username: str = Field(
        min_length=1,
        max_length=254,
        validation_alias=AliasChoices("username", "email"),
    )
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def normalize_login_name(cls, value: str) -> str:
        return value.strip().lower()


class PatientRegisterRequest(PatientCreate):
    model_config = ConfigDict(extra="forbid")


class CompleteProfileRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=32)

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        return normalize_required_phone(value)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr | None
    phone: str | None
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
