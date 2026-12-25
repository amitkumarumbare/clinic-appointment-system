import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import User, UserRole


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with test_session() as db:
        db.add(
            User(
                username="admin",
                email="admin@example.com",
                phone="+1-555-0000",
                full_name="Test Admin",
                password_hash=hash_password("test-password-123"),
                role=UserRole.SUPER_ADMIN,
            )
        )
        db.add(
            User(
                username="legacy_user",
                email="legacy.user@example.com",
                phone=None,
                full_name="Legacy User",
                password_hash=hash_password("legacy-user-password-123"),
                role=UserRole.PATIENT,
            )
        )
        db.commit()

    def override_get_db():
        with test_session() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(engine)
        engine.dispose()
