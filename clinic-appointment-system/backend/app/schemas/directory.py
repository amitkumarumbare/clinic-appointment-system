from datetime import date, time

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.common import (
    USERNAME_FIELD,
    normalize_email,
    normalize_required_phone,
    normalize_username,
)


class DoctorCreate(BaseModel):
    username: str = USERNAME_FIELD
    email: EmailStr | None = None
    full_name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    specialization: str = Field(min_length=2, max_length=120)
    consultation_fee_minor: int = Field(ge=0)
    appointment_duration_minutes: int = Field(default=15, ge=5, le=240)
    appointment_buffer_minutes: int = Field(default=10, ge=0, le=120)
    workday_start_time: time
    workday_end_time: time
    currency_code: str = Field(pattern=r"^[A-Z]{3}$")
    phone: str = Field(min_length=1, max_length=32)
    bio: str | None = Field(default=None, max_length=1000)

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

    @field_validator("full_name", "specialization")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_workday_hours(self) -> "DoctorCreate":
        if self.workday_end_time <= self.workday_start_time:
            raise ValueError("Workday end time must be after start time")
        return self


class DoctorUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    specialization: str | None = Field(default=None, min_length=2, max_length=120)
    consultation_fee_minor: int | None = Field(default=None, ge=0)
    appointment_duration_minutes: int | None = Field(default=None, ge=5, le=240)
    appointment_buffer_minutes: int | None = Field(default=None, ge=0, le=120)
    workday_start_time: time | None = None
    workday_end_time: time | None = None
    currency_code: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    phone: str | None = Field(default=None, max_length=32)
    bio: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None

    @field_validator(
        "full_name",
        "specialization",
        "consultation_fee_minor",
        "appointment_duration_minutes",
        "appointment_buffer_minutes",
        "workday_start_time",
        "workday_end_time",
        "currency_code",
        "is_active",
        mode="before",
    )
    @classmethod
    def reject_null_update_values(cls, value: object) -> object:
        if value is None:
            raise ValueError("Value cannot be null")
        if isinstance(value, str) and not value.strip():
            raise ValueError("Value cannot be blank")
        return value

    @field_validator("phone", mode="before")
    @classmethod
    def reject_empty_phone(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValueError("Mobile number is required")
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_workday_hours(self) -> "DoctorUpdate":
        fields = self.model_fields_set
        start_is_set = "workday_start_time" in fields
        end_is_set = "workday_end_time" in fields
        if start_is_set != end_is_set:
            raise ValueError("Workday start and end times must be updated together")
        if (
            start_is_set
            and self.workday_start_time is not None
            and self.workday_end_time is not None
            and self.workday_end_time <= self.workday_start_time
        ):
            raise ValueError("Workday end time must be after start time")
        return self


class DoctorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    username: str
    email: EmailStr | None
    is_active: bool
    specialization: str
    consultation_fee_minor: int
    appointment_duration_minutes: int
    appointment_buffer_minutes: int
    workday_start_time: time
    workday_end_time: time
    currency_code: str
    phone: str | None
    bio: str | None


class DoctorPage(BaseModel):
    items: list[DoctorResponse]
    total: int
    page: int
    page_size: int


class PatientCreate(BaseModel):
    username: str = USERNAME_FIELD
    email: EmailStr | None = None
    full_name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    date_of_birth: date | None = None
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

    @field_validator("date_of_birth")
    @classmethod
    def reject_future_birth_date(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value


class PatientUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    date_of_birth: date | None = None
    phone: str | None = Field(default=None, max_length=32)

    @field_validator("full_name", mode="before")
    @classmethod
    def reject_blank_or_null_name(cls, value: object) -> object:
        if value is None:
            raise ValueError("Name cannot be null")
        if isinstance(value, str) and not value.strip():
            raise ValueError("Name cannot be blank")
        return value.strip() if isinstance(value, str) else value

    @field_validator("phone", mode="before")
    @classmethod
    def reject_empty_phone(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValueError("Mobile number is required")
        return value.strip() if isinstance(value, str) else value

    @field_validator("date_of_birth")
    @classmethod
    def reject_future_birth_date(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value


class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    username: str
    email: EmailStr | None
    date_of_birth: date | None
    phone: str | None


class PatientPage(BaseModel):
    items: list[PatientResponse]
    total: int
    page: int
    page_size: int
