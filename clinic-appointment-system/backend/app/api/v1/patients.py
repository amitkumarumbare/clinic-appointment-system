from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import PatientProfile, User, UserRole
from app.repositories.directory import list_patients
from app.schemas.directory import PatientCreate, PatientPage, PatientResponse, PatientUpdate
from app.services.directory import (
    DirectoryConflict,
    create_patient,
    find_patient,
    update_patient,
)


router = APIRouter(prefix="/patients", tags=["Patients"])
STAFF_ROLES = (UserRole.SUPER_ADMIN, UserRole.RECEPTIONIST)


def _response(profile: PatientProfile) -> PatientResponse:
    return PatientResponse(
        id=profile.id,
        full_name=profile.user.full_name,
        username=profile.user.username,
        email=profile.user.email,
        date_of_birth=profile.date_of_birth,
        phone=profile.user.phone,
    )


@router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
def create_patient_endpoint(
    payload: PatientCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> PatientResponse:
    try:
        return _response(create_patient(db, payload))
    except DirectoryConflict as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get("", response_model=PatientPage)
def read_patients(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> PatientPage:
    items, total = list_patients(db, offset=(page - 1) * page_size, limit=page_size)
    return PatientPage(
        items=[_response(profile) for profile in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{patient_id}", response_model=PatientResponse)
def read_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PatientResponse:
    profile = find_patient(db, patient_id)
    if profile is None or not profile.user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    if current_user.role not in STAFF_ROLES and (
        current_user.role != UserRole.PATIENT or current_user.id != profile.user_id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return _response(profile)


@router.patch("/{patient_id}", response_model=PatientResponse)
def edit_patient(
    patient_id: int,
    payload: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PatientResponse:
    profile = find_patient(db, patient_id)
    if profile is None or not profile.user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    is_staff = current_user.role in STAFF_ROLES
    is_owner = current_user.role == UserRole.PATIENT and current_user.id == profile.user_id
    if not is_staff and not is_owner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return _response(update_patient(db, profile, payload))
