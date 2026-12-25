from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.user import DoctorProfile, PatientProfile, User, UserRole


def get_doctor(db: Session, profile_id: int) -> DoctorProfile | None:
    return db.scalar(
        select(DoctorProfile)
        .options(joinedload(DoctorProfile.user))
        .where(DoctorProfile.id == profile_id)
    )


def list_doctors(
    db: Session,
    *,
    offset: int,
    limit: int,
    include_inactive: bool,
) -> tuple[list[DoctorProfile], int]:
    statement = (
        select(DoctorProfile)
        .join(DoctorProfile.user)
        .options(joinedload(DoctorProfile.user))
        .order_by(DoctorProfile.id)
        .offset(offset)
        .limit(limit)
    )
    count_statement = select(func.count(DoctorProfile.id)).join(DoctorProfile.user)
    if not include_inactive:
        statement = statement.where(User.is_active.is_(True))
        count_statement = count_statement.where(User.is_active.is_(True))
    return list(db.scalars(statement).all()), db.scalar(count_statement) or 0


def get_patient(db: Session, profile_id: int) -> PatientProfile | None:
    return db.scalar(
        select(PatientProfile)
        .options(joinedload(PatientProfile.user))
        .where(PatientProfile.id == profile_id)
    )


def list_patients(
    db: Session,
    *,
    offset: int,
    limit: int,
) -> tuple[list[PatientProfile], int]:
    statement = (
        select(PatientProfile)
        .join(PatientProfile.user)
        .options(joinedload(PatientProfile.user))
        .where(User.is_active.is_(True), User.role == UserRole.PATIENT)
        .order_by(PatientProfile.id)
        .offset(offset)
        .limit(limit)
    )
    count_statement = (
        select(func.count(PatientProfile.id))
        .join(PatientProfile.user)
        .where(User.is_active.is_(True), User.role == UserRole.PATIENT)
    )
    return list(db.scalars(statement).all()), db.scalar(count_statement) or 0
