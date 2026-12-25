from datetime import date, datetime, time, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AppointmentCreate(BaseModel):
    doctor_id: int = Field(gt=0)
    starts_at: datetime
    reason: str | None = Field(default=None, max_length=1000)

    @field_validator("starts_at")
    @classmethod
    def require_future_timezone_aware_time(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Appointment time must include a timezone")
        value = value.astimezone(timezone.utc)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Appointment time must be in the future")
        return value

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class AppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doctor_id: int
    doctor_name: str
    patient_id: int
    patient_name: str
    starts_at: datetime
    duration_minutes: int
    buffer_minutes: int
    reason: str | None
    status: str
    created_at: datetime


class BookedPeriod(BaseModel):
    start_time: time
    end_time: time


class DoctorAvailabilityResponse(BaseModel):
    doctor_id: int
    date: date
    workday_start_time: time
    workday_end_time: time
    duration_minutes: int
    buffer_minutes: int
    booked_periods: list[BookedPeriod]
