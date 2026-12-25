from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import DoctorProfile, PatientProfile, User, UserRole
from app.repositories.directory import get_doctor, get_patient
from app.schemas.directory import DoctorCreate, DoctorUpdate, PatientCreate, PatientUpdate


class DirectoryConflict(Exception):
    pass


def create_doctor(db: Session, payload: DoctorCreate) -> DoctorProfile:
    user = User(
        username=payload.username,
        email=str(payload.email).lower() if payload.email else None,
        phone=payload.phone,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.DOCTOR,
    )
    profile = DoctorProfile(
        user=user,
        specialization=payload.specialization.strip(),
        consultation_fee_minor=payload.consultation_fee_minor,
        appointment_duration_minutes=payload.appointment_duration_minutes,
        appointment_buffer_minutes=payload.appointment_buffer_minutes,
        workday_start_time=payload.workday_start_time,
        workday_end_time=payload.workday_end_time,
        currency_code=payload.currency_code,
        bio=payload.bio,
    )
    db.add(profile)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DirectoryConflict("A user with this username or email already exists") from None
    db.refresh(profile)
    return profile


def update_doctor(
    db: Session,
    profile: DoctorProfile,
    payload: DoctorUpdate,
) -> DoctorProfile:
    values = payload.model_dump(exclude_unset=True)
    for field in ("full_name", "is_active", "phone"):
        if field in values:
            setattr(profile.user, field, values.pop(field))
    for field, value in values.items():
        setattr(profile, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(profile)
    return profile


def create_patient(db: Session, payload: PatientCreate) -> PatientProfile:
    user = User(
        username=payload.username,
        email=str(payload.email).lower() if payload.email else None,
        phone=payload.phone,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.PATIENT,
    )
    profile = PatientProfile(
        user=user,
        date_of_birth=payload.date_of_birth,
    )
    db.add(profile)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DirectoryConflict("A user with this username or email already exists") from None
    db.refresh(profile)
    return profile


def update_patient(
    db: Session,
    profile: PatientProfile,
    payload: PatientUpdate,
) -> PatientProfile:
    values = payload.model_dump(exclude_unset=True)
    if "full_name" in values:
        profile.user.full_name = values.pop("full_name").strip()
    if "phone" in values:
        profile.user.phone = values.pop("phone")
    for field, value in values.items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile


def find_doctor(db: Session, profile_id: int) -> DoctorProfile | None:
    return get_doctor(db, profile_id)


def find_patient(db: Session, profile_id: int) -> PatientProfile | None:
    return get_patient(db, profile_id)
