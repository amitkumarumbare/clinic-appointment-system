from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.appointment import Appointment
from app.models.user import DoctorProfile, PatientProfile, User, UserRole
from app.schemas.appointments import AppointmentCreate, AppointmentResponse


router = APIRouter(prefix="/appointments", tags=["Appointments"])
STAFF_ROLES = (UserRole.SUPER_ADMIN, UserRole.RECEPTIONIST)
CLINIC_TIMEZONE = timezone(timedelta(hours=5, minutes=30), name="IST")
MAX_APPOINTMENT_HOLD = timedelta(minutes=360)
BOOKING_HOLD_STATUSES = ("pending", "confirmed")


def _response(appointment: Appointment) -> AppointmentResponse:
    starts_at = appointment.starts_at
    if starts_at.tzinfo is None:
        starts_at = starts_at.replace(tzinfo=timezone.utc)
    created_at = appointment.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return AppointmentResponse(
        id=appointment.id,
        doctor_id=appointment.doctor_id,
        doctor_name=appointment.doctor.user.full_name,
        patient_id=appointment.patient_id,
        patient_name=appointment.patient.user.full_name,
        starts_at=starts_at,
        duration_minutes=appointment.duration_minutes,
        buffer_minutes=appointment.buffer_minutes,
        reason=appointment.reason,
        status=appointment.status,
        created_at=created_at,
    )


@router.post("", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AppointmentResponse:
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only patients can book appointments",
        )

    doctor = db.scalar(
        select(DoctorProfile)
        .join(DoctorProfile.user)
        .where(
            DoctorProfile.id == payload.doctor_id,
            User.is_active.is_(True),
        )
        .with_for_update()
    )
    patient = db.scalar(
        select(PatientProfile)
        .where(PatientProfile.user_id == current_user.id)
        .with_for_update()
    )
    if patient is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Patient profile not found")
    if doctor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")

    starts_at = payload.starts_at.replace(tzinfo=None)
    requested_hold = timedelta(
        minutes=doctor.appointment_duration_minutes
        + doctor.appointment_buffer_minutes
    )
    local_starts_at = payload.starts_at.astimezone(CLINIC_TIMEZONE)
    workday_start = datetime.combine(
        local_starts_at.date(),
        doctor.workday_start_time,
        tzinfo=CLINIC_TIMEZONE,
    )
    workday_end = datetime.combine(
        local_starts_at.date(),
        doctor.workday_end_time,
        tzinfo=CLINIC_TIMEZONE,
    )
    if local_starts_at < workday_start or local_starts_at + requested_hold > workday_end:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "The appointment and buffer must fit within the doctor's "
                f"working hours ({doctor.workday_start_time:%H:%M}-"
                f"{doctor.workday_end_time:%H:%M} IST)"
            ),
        )

    existing_appointments = db.scalars(
        select(Appointment).where(
            Appointment.doctor_id == doctor.id,
            Appointment.status.in_(BOOKING_HOLD_STATUSES),
            Appointment.starts_at > starts_at - MAX_APPOINTMENT_HOLD,
            Appointment.starts_at < starts_at + requested_hold,
        )
    ).all()
    has_schedule_conflict = any(
        (
            existing.starts_at
            + timedelta(minutes=existing.duration_minutes + existing.buffer_minutes)
            > starts_at
        )
        if existing.starts_at <= starts_at
        else existing.starts_at < starts_at + requested_hold
        for existing in existing_appointments
    )
    if has_schedule_conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This appointment overlaps another visit or its configured buffer"
            ),
        )

    clinic_date = payload.starts_at.astimezone(CLINIC_TIMEZONE).date()
    clinic_day_start = datetime.combine(
        clinic_date,
        time.min,
        tzinfo=CLINIC_TIMEZONE,
    ).astimezone(timezone.utc).replace(tzinfo=None)
    clinic_day_end = (
        datetime.combine(
            clinic_date + timedelta(days=1),
            time.min,
            tzinfo=CLINIC_TIMEZONE,
        )
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )
    patient_conflict = db.scalar(
        select(Appointment.id)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status.in_(BOOKING_HOLD_STATUSES),
            Appointment.starts_at >= clinic_day_start,
            Appointment.starts_at < clinic_day_end,
        )
        .limit(1)
    )
    if patient_conflict is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You can book only one appointment per day",
        )

    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor.id,
        starts_at=starts_at,
        duration_minutes=doctor.appointment_duration_minutes,
        buffer_minutes=doctor.appointment_buffer_minutes,
        reason=payload.reason,
    )
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This doctor already has an appointment at that time",
        ) from error

    appointment = db.execute(
        select(Appointment)
        .options(
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
            joinedload(Appointment.patient).joinedload(PatientProfile.user),
        )
        .where(Appointment.id == appointment.id)
    ).scalar_one()
    return _response(appointment)


@router.get("", response_model=list[AppointmentResponse])
def read_appointments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AppointmentResponse]:
    statement = (
        select(Appointment)
        .options(
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
            joinedload(Appointment.patient).joinedload(PatientProfile.user),
        )
        .order_by(Appointment.starts_at)
    )
    if current_user.role == UserRole.PATIENT:
        statement = statement.join(Appointment.patient).where(
            PatientProfile.user_id == current_user.id
        )
    elif current_user.role == UserRole.DOCTOR:
        statement = statement.join(Appointment.doctor).where(
            DoctorProfile.user_id == current_user.id
        )
    elif current_user.role not in STAFF_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    return [_response(item) for item in db.scalars(statement).unique().all()]


@router.post("/{appointment_id}/confirm", response_model=AppointmentResponse)
def confirm_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> AppointmentResponse:
    appointment = db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
            joinedload(Appointment.patient).joinedload(PatientProfile.user),
        )
        .where(Appointment.id == appointment_id)
        .with_for_update()
    )
    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        )
    if appointment.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending appointments can be confirmed",
        )

    appointment.status = "confirmed"
    db.commit()
    db.refresh(appointment)
    return _response(appointment)


@router.post("/{appointment_id}/reject", response_model=AppointmentResponse)
def reject_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> AppointmentResponse:
    appointment = db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
            joinedload(Appointment.patient).joinedload(PatientProfile.user),
        )
        .where(Appointment.id == appointment_id)
        .with_for_update()
    )
    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found",
        )
    if appointment.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending appointments can be rejected",
        )

    appointment.status = "rejected"
    db.commit()
    db.refresh(appointment)
    return _response(appointment)
