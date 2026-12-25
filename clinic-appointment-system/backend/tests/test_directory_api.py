import pytest
from fastapi.testclient import TestClient


def _login(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_staff_can_create_and_list_doctors_and_patients(client: TestClient) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    headers = _auth(admin_token)

    doctor_response = client.post(
        "/api/v1/doctors",
        headers=headers,
        json={
            "username": "doctor_one",
            "email": "doctor@example.com",
            "full_name": "Doctor One",
            "password": "doctor-password-123",
            "phone": "+1-555-0101",
            "specialization": "Cardiology",
            "consultation_fee_minor": 12500,
            "workday_start_time": "09:00",
            "workday_end_time": "17:00",
            "currency_code": "INR",
        },
    )
    assert doctor_response.status_code == 201
    doctor = doctor_response.json()
    assert doctor["consultation_fee_minor"] == 12500
    assert doctor["appointment_duration_minutes"] == 15
    assert doctor["appointment_buffer_minutes"] == 10
    assert "password_hash" not in doctor

    patient_response = client.post(
        "/api/v1/patients",
        headers=headers,
        json={
            "username": "patient_one",
            "email": "patient@example.com",
            "full_name": "Patient One",
            "password": "patient-password-123",
            "date_of_birth": "1990-04-12",
            "phone": "+1-555-0100",
        },
    )
    assert patient_response.status_code == 201
    patient = patient_response.json()

    doctor_page = client.get("/api/v1/doctors?page=1&page_size=1", headers=headers)
    assert doctor_page.status_code == 200
    assert doctor_page.json()["total"] == 1
    assert doctor_page.json()["items"][0]["id"] == doctor["id"]

    patient_page = client.get("/api/v1/patients", headers=headers)
    assert patient_page.status_code == 200
    assert patient_page.json()["total"] == 1
    assert patient_page.json()["items"][0]["id"] == patient["id"]


def test_doctor_appointment_duration_and_buffer_can_be_configured(
    client: TestClient,
) -> None:
    headers = _auth(_login(client, "admin@example.com", "test-password-123"))
    created = client.post(
        "/api/v1/doctors",
        headers=headers,
        json={
            "username": "timed_doctor",
            "email": "timed.doctor@example.com",
            "full_name": "Timed Doctor",
            "password": "timed-doctor-password",
            "phone": "+1-555-0102",
            "specialization": "Neurology",
            "consultation_fee_minor": 12500,
            "appointment_duration_minutes": 30,
            "appointment_buffer_minutes": 20,
            "workday_start_time": "08:00",
            "workday_end_time": "16:00",
            "currency_code": "INR",
        },
    )
    assert created.status_code == 201
    assert created.json()["appointment_duration_minutes"] == 30
    assert created.json()["appointment_buffer_minutes"] == 20
    assert created.json()["workday_start_time"] == "08:00:00"
    assert created.json()["workday_end_time"] == "16:00:00"

    updated = client.patch(
        f"/api/v1/doctors/{created.json()['id']}",
        headers=headers,
        json={
            "appointment_duration_minutes": 45,
            "appointment_buffer_minutes": 5,
            "workday_start_time": "10:00",
            "workday_end_time": "18:00",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["appointment_duration_minutes"] == 45
    assert updated.json()["appointment_buffer_minutes"] == 5
    assert updated.json()["workday_start_time"] == "10:00:00"
    assert updated.json()["workday_end_time"] == "18:00:00"


def test_doctor_can_add_doctor_but_cannot_edit_profiles(client: TestClient) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    first_doctor = client.post(
        "/api/v1/doctors",
        headers=_auth(admin_token),
        json={
            "username": "first_doctor",
            "email": "first.doctor@example.com",
            "full_name": "First Doctor",
            "password": "first-doctor-password",
            "phone": "+1-555-0103",
            "specialization": "Cardiology",
            "consultation_fee_minor": 12500,
            "workday_start_time": "09:00",
            "workday_end_time": "17:00",
            "currency_code": "INR",
        },
    )
    assert first_doctor.status_code == 201
    doctor_token = _login(
        client,
        "first.doctor@example.com",
        "first-doctor-password",
    )

    created = client.post(
        "/api/v1/doctors",
        headers=_auth(doctor_token),
        json={
            "username": "second_doctor",
            "email": "second.doctor@example.com",
            "full_name": "Second Doctor",
            "password": "second-doctor-password",
            "phone": "+1-555-0104",
            "specialization": "Neurology",
            "consultation_fee_minor": 15000,
            "workday_start_time": "09:00",
            "workday_end_time": "17:00",
            "currency_code": "INR",
        },
    )
    assert created.status_code == 201

    edit_attempt = client.patch(
        f"/api/v1/doctors/{created.json()['id']}",
        headers=_auth(doctor_token),
        json={"specialization": "Pediatrics"},
    )
    assert edit_attempt.status_code == 403


def test_patient_access_is_limited_to_own_profile(client: TestClient) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    headers = _auth(admin_token)
    patient_ids = []
    for email, name in (
        ("one@example.com", "Patient One"),
        ("two@example.com", "Patient Two"),
    ):
        response = client.post(
            "/api/v1/patients",
            headers=headers,
            json={
                "username": email.split("@", 1)[0].replace(".", "_"),
                "email": email,
                "full_name": name,
                "password": "patient-password-123",
                "phone": "+1-555-0110",
            },
        )
        assert response.status_code == 201
        patient_ids.append(response.json()["id"])

    patient_token = _login(client, "one@example.com", "patient-password-123")
    patient_headers = _auth(patient_token)
    own_response = client.get(f"/api/v1/patients/{patient_ids[0]}", headers=patient_headers)
    assert own_response.status_code == 200
    other_response = client.get(f"/api/v1/patients/{patient_ids[1]}", headers=patient_headers)
    assert other_response.status_code == 404
    list_response = client.get("/api/v1/patients", headers=patient_headers)
    assert list_response.status_code == 403

    update_response = client.patch(
        f"/api/v1/patients/{patient_ids[0]}",
        headers=patient_headers,
        json={"phone": "+1-555-0199"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["phone"] == "+1-555-0199"


def test_duplicate_user_email_returns_conflict(client: TestClient) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    response = client.post(
        "/api/v1/patients",
        headers=_auth(admin_token),
        json={
            "username": "duplicate_email",
            "email": "admin@example.com",
            "full_name": "Duplicate User",
            "password": "patient-password-123",
            "phone": "+1-555-0111",
        },
    )
    assert response.status_code == 409


def test_directory_rejects_invalid_values_and_unauthorized_writes(client: TestClient) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    response = client.post(
        "/api/v1/doctors",
        headers=_auth(admin_token),
        json={
            "username": "invalid_doctor",
            "email": "doctor@example.com",
            "full_name": "Doctor One",
            "password": "short",
            "phone": "+1-555-0112",
            "specialization": "Cardiology",
            "consultation_fee_minor": -1,
            "workday_start_time": "09:00",
            "workday_end_time": "17:00",
            "currency_code": "usd",
        },
    )
    assert response.status_code == 422

    patient_response = client.post(
        "/api/v1/patients",
        headers=_auth(admin_token),
        json={
            "username": "patient_one",
            "email": "patient@example.com",
            "full_name": "Patient One",
            "password": "patient-password-123",
            "phone": "+1-555-0113",
        },
    )
    assert patient_response.status_code == 201
    patient_token = _login(client, "patient@example.com", "patient-password-123")
    denied = client.post(
        "/api/v1/doctors",
        headers=_auth(patient_token),
        json={
            "username": "another_doctor",
            "email": "another-doctor@example.com",
            "full_name": "Doctor Two",
            "password": "doctor-password-123",
            "phone": "+1-555-0114",
            "specialization": "Neurology",
            "consultation_fee_minor": 1000,
            "workday_start_time": "09:00",
            "workday_end_time": "17:00",
            "currency_code": "INR",
        },
    )
    assert denied.status_code == 403


def test_only_super_admin_can_create_receptionists(client: TestClient) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    headers = _auth(admin_token)
    payload = {
        "username": "receptionist_one",
        "email": "receptionist@example.com",
        "full_name": "Front Desk",
        "password": "receptionist-password",
        "phone": "+1-555-0115",
    }

    created = client.post("/api/v1/staff/receptionists", headers=headers, json=payload)

    assert created.status_code == 201
    assert created.json()["role"] == "receptionist"
    assert "password_hash" not in created.json()

    listed = client.get("/api/v1/staff/receptionists", headers=headers)
    assert listed.status_code == 200
    assert [item["email"] for item in listed.json()] == ["receptionist@example.com"]

    receptionist_token = _login(
        client,
        "receptionist@example.com",
        "receptionist-password",
    )
    denied = client.post(
        "/api/v1/staff/receptionists",
        headers=_auth(receptionist_token),
        json={**payload, "email": "another.receptionist@example.com"},
    )
    assert denied.status_code == 403

    duplicate = client.post("/api/v1/staff/receptionists", headers=headers, json=payload)
    assert duplicate.status_code == 409


def test_profile_updates_reject_null_for_required_fields(client: TestClient) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    created = client.post(
        "/api/v1/patients",
        headers=_auth(admin_token),
        json={
            "username": "patient_one",
            "email": "patient@example.com",
            "full_name": "Patient One",
            "password": "patient-password-123",
            "phone": "+1-555-0116",
        },
    )
    assert created.status_code == 201
    response = client.patch(
        f"/api/v1/patients/{created.json()['id']}",
        headers=_auth(admin_token),
        json={"full_name": None},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("page_size", [0, 101])
def test_directory_pagination_is_bounded(client: TestClient, page_size: int) -> None:
    admin_token = _login(client, "admin@example.com", "test-password-123")
    response = client.get(
        f"/api/v1/doctors?page_size={page_size}",
        headers=_auth(admin_token),
    )
    assert response.status_code == 422
