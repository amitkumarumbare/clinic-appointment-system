from fastapi.testclient import TestClient


def test_patient_registration_returns_jwt_for_authenticated_api(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "new_patient",
            "email": "new.patient@example.com",
            "full_name": "New Patient",
            "password": "new-patient-password-123",
            "phone": "+1-555-0101",
        },
    )

    assert response.status_code == 201
    tokens = response.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]

    current_user = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert current_user.status_code == 200
    assert current_user.json()["username"] == "new_patient"
    assert current_user.json()["email"] == "new.patient@example.com"
    assert current_user.json()["phone"] == "+1-555-0101"
    assert current_user.json()["role"] == "patient"


def test_patient_registration_rejects_duplicate_and_role_assignment(
    client: TestClient,
) -> None:
    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "username": "duplicate",
            "email": "admin@example.com",
            "full_name": "Duplicate",
            "password": "new-patient-password-123",
            "phone": "+1-555-0102",
        },
    )
    assert duplicate.status_code == 409

    role_assignment = client.post(
        "/api/v1/auth/register",
        json={
            "username": "not_admin",
            "email": "not-admin@example.com",
            "full_name": "Not Admin",
            "password": "new-patient-password-123",
            "phone": "+1-555-0103",
            "role": "super_admin",
        },
    )
    assert role_assignment.status_code == 422


def test_registration_uses_username_and_mobile_with_optional_email(
    client: TestClient,
) -> None:
    missing_phone = client.post(
        "/api/v1/auth/register",
        json={
            "username": "no_phone",
            "full_name": "No Phone",
            "password": "no-phone-password-123",
        },
    )
    assert missing_phone.status_code == 422

    missing_username = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "No Username",
            "password": "no-username-password-123",
            "phone": "+1-555-0104",
        },
    )
    assert missing_username.status_code == 422

    registered = client.post(
        "/api/v1/auth/register",
        json={
            "username": "no_email",
            "full_name": "No Email",
            "password": "no-email-password-123",
            "phone": "+1-555-0105",
        },
    )
    assert registered.status_code == 201
    tokens = registered.json()
    user = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    ).json()
    assert user["username"] == "no_email"
    assert user["email"] is None

    login_response = client.post(
        "/api/v1/auth/login",
        json={"username": "NO_EMAIL", "password": "no-email-password-123"},
    )
    assert login_response.status_code == 200


def test_login_me_refresh_rotation_and_logout(client: TestClient) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "ADMIN@example.com", "password": "test-password-123"},
    )
    assert login_response.status_code == 200
    original_tokens = login_response.json()

    me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {original_tokens['access_token']}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "admin@example.com"
    assert me_response.json()["role"] == "super_admin"
    assert "password_hash" not in me_response.json()

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_tokens["refresh_token"]},
    )
    assert refresh_response.status_code == 200
    rotated_tokens = refresh_response.json()
    assert rotated_tokens["refresh_token"] != original_tokens["refresh_token"]

    replay_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_tokens["refresh_token"]},
    )
    assert replay_response.status_code == 401

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": rotated_tokens["refresh_token"]},
    )
    assert logout_response.status_code == 204
    after_logout = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated_tokens["refresh_token"]},
    )
    assert after_logout.status_code == 401


def test_login_rejects_invalid_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "incorrect-password"},
    )
    assert response.status_code == 401


def test_current_user_requires_access_token(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_legacy_user_must_add_mobile_before_access(client: TestClient) -> None:
    tokens = client.post(
        "/api/v1/auth/login",
        json={"username": "legacy.user@example.com", "password": "legacy-user-password-123"},
    ).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    profile = client.get("/api/v1/auth/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["phone"] is None

    blocked = client.get("/api/v1/doctors", headers=headers)
    assert blocked.status_code == 403

    completed = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"phone": "+1-555-0198"},
    )
    assert completed.status_code == 200
    assert completed.json()["phone"] == "+1-555-0198"
    assert client.get("/api/v1/doctors", headers=headers).status_code == 200
