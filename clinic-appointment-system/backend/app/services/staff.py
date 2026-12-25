from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole
from app.schemas.staff import ReceptionistCreate


class StaffConflict(Exception):
    pass


def create_receptionist(db: Session, payload: ReceptionistCreate) -> User:
    receptionist = User(
        username=payload.username,
        email=str(payload.email).strip().lower() if payload.email else None,
        phone=payload.phone,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.RECEPTIONIST,
    )
    db.add(receptionist)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise StaffConflict("A user with this username or email already exists") from error
    db.refresh(receptionist)
    return receptionist
