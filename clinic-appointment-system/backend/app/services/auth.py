from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.user import PatientProfile, RefreshSession, User, UserRole
from app.repositories.users import (
    get_refresh_session_for_update,
    get_user_by_email,
    get_user_by_username,
)
from app.schemas.auth import PatientRegisterRequest, TokenResponse


class AuthenticationError(Exception):
    pass


class RegistrationConflict(Exception):
    pass


def _new_refresh_session(user: User, token: str) -> RefreshSession:
    return RefreshSession(
        user=user,
        token_hash=hash_refresh_token(token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def _token_response(user: User, refresh_token: str) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def login(db: Session, username: str, password: str) -> TokenResponse:
    normalized_username = username.strip().lower()
    user = get_user_by_username(db, normalized_username)
    if user is None and "@" in normalized_username:
        user = get_user_by_email(db, normalized_username)
    if user is None or not verify_password(password, user.password_hash) or not user.is_active:
        raise AuthenticationError("Invalid username or password")

    refresh_token = create_refresh_token()
    db.add(_new_refresh_session(user, refresh_token))
    db.commit()
    return _token_response(user, refresh_token)


def register_patient(
    db: Session,
    payload: PatientRegisterRequest,
) -> TokenResponse:
    user = User(
        username=payload.username,
        email=str(payload.email).strip().lower() if payload.email else None,
        phone=payload.phone,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.PATIENT,
    )
    profile = PatientProfile(
        user=user,
        date_of_birth=payload.date_of_birth,
    )
    refresh_token = create_refresh_token()
    db.add(user)
    db.add(profile)
    db.add(_new_refresh_session(user, refresh_token))
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise RegistrationConflict("A user with this username or email already exists") from error
    return _token_response(user, refresh_token)


def rotate_refresh_token(db: Session, token: str) -> TokenResponse:
    session = get_refresh_session_for_update(db, hash_refresh_token(token))
    now = datetime.now(timezone.utc)
    if session is None or session.revoked_at is not None:
        raise AuthenticationError("Invalid refresh token")

    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now or not session.user.is_active:
        raise AuthenticationError("Invalid refresh token")

    user = session.user
    session.revoked_at = now
    next_refresh_token = create_refresh_token()
    db.add(_new_refresh_session(user, next_refresh_token))
    db.commit()
    return _token_response(user, next_refresh_token)


def revoke_refresh_token(db: Session, token: str) -> None:
    session = get_refresh_session_for_update(db, hash_refresh_token(token))
    if session is not None and session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
