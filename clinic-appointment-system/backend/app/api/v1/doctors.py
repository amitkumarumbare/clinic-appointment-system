from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.appointment import Appointment
from app.models.user import DoctorProfile, User, UserRole
from app.repositories.directory import list_doctors
from app.schemas.directory import DoctorCreate, DoctorPage, DoctorResponse, DoctorUpdate
from app.schemas.appointments import BookedPeriod, DoctorAvailabilityResponse
from app.services.directory import DirectoryConflict, create_doctor, find_doctor, update_doctor


router = APIRouter(prefix="/doctors", tags=["Doctors"])
STAFF_ROLES = (UserRole.SUPER_ADMIN, UserRole.RECEPTIONIST)
DOCTOR_CREATION_ROLES = (*STAFF_ROLES, UserRole.DOCTOR)
CLINIC_TIMEZONE = timezone(timedelta(hours=5, minutes=30), name="IST")
BOOKING_HOLD_STATUSES = ("pending", "confirmed")


def _response(profile: DoctorProfile) -> DoctorResponse:
    return DoctorResponse(
        id=profile.id,
        full_name=profile.user.full_name,
        username=profile.user.username,
        email=profile.user.email,
        is_active=profile.user.is_active,
        specialization=profile.specialization,
        consultation_fee_minor=profile.consultation_fee_minor,
        appointment_duration_minutes=profile.appointment_duration_minutes,
        appointment_buffer_minutes=profile.appointment_buffer_minutes,
        workday_start_time=profile.workday_start_time,
        workday_end_time=profile.workday_end_time,
        currency_code=profile.currency_code,
        phone=profile.user.phone,
        bio=profile.bio,
    )


@router.post("", response_model=DoctorResponse, status_code=status.HTTP_201_CREATED)
def create_doctor_endpoint(
    payload: DoctorCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*DOCTOR_CREATION_ROLES)),
) -> DoctorResponse:
    try:
        return _response(create_doctor(db, payload))
    except DirectoryConflict as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get("", response_model=DoctorPage)
def read_doctors(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DoctorPage:
    items, total = list_doctors(
        db,
        offset=(page - 1) * page_size,
        limit=page_size,
        include_inactive=current_user.role in STAFF_ROLES,
    )
    return DoctorPage(
        items=[_response(profile) for profile in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{doctor_id}/availability", response_model=DoctorAvailabilityResponse)
def read_doctor_availability(
    doctor_id: int,
    appointment_date: date = Query(alias="date"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DoctorAvailabilityResponse:
    profile = find_doctor(db, doctor_id)
    if profile is None or (
        not profile.user.is_active and current_user.role not in STAFF_ROLES
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")

    day_start = datetime.combine(
        appointment_date,
        time.min,
        tzinfo=CLINIC_TIMEZONE,
    ).astimezone(timezone.utc).replace(tzinfo=None)
    day_end = (
        datetime.combine(
            appointment_date + timedelta(days=1),
            time.min,
            tzinfo=CLINIC_TIMEZONE,
        )
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )
    appointments = db.scalars(
        select(Appointment)
        .where(
            Appointment.doctor_id == doctor_id,
            Appointment.status.in_(BOOKING_HOLD_STATUSES),
            Appointment.starts_at >= day_start,
            Appointment.starts_at < day_end,
        )
        .order_by(Appointment.starts_at)
    ).all()
    booked_periods = []
    for appointment in appointments:
        start = appointment.starts_at.replace(tzinfo=timezone.utc).astimezone(CLINIC_TIMEZONE)
        end = (
            appointment.starts_at
            + timedelta(minutes=appointment.duration_minutes + appointment.buffer_minutes)
        ).replace(tzinfo=timezone.utc).astimezone(CLINIC_TIMEZONE)
        booked_periods.append(
            BookedPeriod(
                start_time=start.time().replace(tzinfo=None),
                end_time=end.time().replace(tzinfo=None),
            )
        )

    return DoctorAvailabilityResponse(
        doctor_id=profile.id,
        date=appointment_date,
        workday_start_time=profile.workday_start_time,
        workday_end_time=profile.workday_end_time,
        duration_minutes=profile.appointment_duration_minutes,
        buffer_minutes=profile.appointment_buffer_minutes,
        booked_periods=booked_periods,
    )


@router.get("/{doctor_id}", response_model=DoctorResponse)
def read_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DoctorResponse:
    profile = find_doctor(db, doctor_id)
    if profile is None or (
        not profile.user.is_active and current_user.role not in STAFF_ROLES
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    return _response(profile)


@router.patch("/{doctor_id}", response_model=DoctorResponse)
def edit_doctor(
    doctor_id: int,
    payload: DoctorUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> DoctorResponse:
    profile = find_doctor(db, doctor_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    return _response(update_doctor(db, profile, payload))
