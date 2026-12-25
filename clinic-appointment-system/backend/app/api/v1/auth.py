from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_authenticated_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    CompleteProfileRequest,
    PatientRegisterRequest,
    RefreshRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth import (
    AuthenticationError,
    login,
    register_patient,
    RegistrationConflict,
    revoke_refresh_token,
    rotate_refresh_token,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: PatientRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        return register_patient(db, payload)
    except RegistrationConflict as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.post("/login", response_model=TokenResponse)
def create_session(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        return login(db, payload.username, payload.password)
    except AuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    payload: RefreshRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        return rotate_refresh_token(db, payload.refresh_token)
    except AuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        ) from error


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)) -> None:
    revoke_refresh_token(db, payload.refresh_token)


@router.get("/me", response_model=UserResponse)
def read_current_user(
    user: User = Depends(get_authenticated_user),
) -> User:
    return user


@router.patch("/me", response_model=UserResponse)
def complete_current_user_profile(
    payload: CompleteProfileRequest,
    user: User = Depends(get_authenticated_user),
    db: Session = Depends(get_db),
) -> User:
    user.phone = payload.phone
    db.commit()
    db.refresh(user)
    return user
