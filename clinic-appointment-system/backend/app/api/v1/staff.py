from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import UserResponse
from app.schemas.staff import ReceptionistCreate
from app.services.staff import StaffConflict, create_receptionist


router = APIRouter(prefix="/staff", tags=["Staff"])


@router.get("/receptionists", response_model=list[UserResponse])
def read_receptionists(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> list[User]:
    return list(
        db.scalars(
            select(User)
            .where(User.role == UserRole.RECEPTIONIST)
            .order_by(User.full_name, User.id)
        ).all()
    )


@router.post(
    "/receptionists",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_receptionist(
    payload: ReceptionistCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> User:
    try:
        return create_receptionist(db, payload)
    except StaffConflict as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
