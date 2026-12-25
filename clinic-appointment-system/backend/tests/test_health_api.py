from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db.session import get_db
from app.main import app


def test_health_checks_database_connection(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "connected"}


def test_database_failure_returns_service_unavailable(client: TestClient) -> None:
    def failing_get_db():
        class FailingSession:
            def execute(self, statement):
                raise OperationalError("SELECT 1", {}, ConnectionError("unavailable"))

        yield FailingSession()

    previous_override = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = failing_get_db
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides[get_db] = previous_override

    assert response.status_code == 503
    assert response.json() == {"detail": "Database temporarily unavailable"}
