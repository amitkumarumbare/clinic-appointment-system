from datetime import datetime, time, timedelta, timezone

from fastapi.testclient import TestClient


def _create_doctor(client: TestClient) -> tuple[int, str, str]:
    admin_tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "test-password-123"},
    ).json()
    headers = {"Authorization": f"Bearer {admin_tokens['access_token']}"}
    response = client.post(
        "/api/v1/doctors",
        headers=headers,
        json={
            "username": "bookable_doctor",
            "email": "bookable.doctor@example.com",
            "full_name": "Bookable Doctor",
            "password": "bookable-doctor-password",
            "phone": "+1-555-0200",
            "specialization": "Cardiology",
            "consultation_fee_minor": 5000,
            "workday_start_time": "00:00",
            "workday_end_time": "23:59",
            "currency_code": "INR",
        },
    )
    assert response.status_code == 201
    doctor_tokens = client.post(
        "/api/v1/auth/login",
        json={
            "email": "bookable.doctor@example.com",
            "password": "bookable-doctor-password",
        },
    ).json()
    return (
        response.json()["id"],
        headers["Authorization"],
        f"Bearer {doctor_tokens['access_token']}",
    )


def _register_patient(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": email.split("@", 1)[0].replace(".", "_"),
            "email": email,
            "full_name": "Booking Patient",
            "password": "booking-patient-password",
            "phone": "+1-555-0201",
        },
    )
    assert response.status_code == 201
    return f"Bearer {response.json()['access_token']}"


def test_patient_can_book_and_view_appointment(client: TestClient) -> None:
    doctor_id, _, _ = _create_doctor(client)
    patient_token = _register_patient(client, "booking.patient@example.com")
    starts_at = (datetime.now(timezone.utc) + timedelta(days=2)).replace(
        minute=0, second=0, microsecond=0
    )
    payload = {
        "doctor_id": doctor_id,
        "starts_at": starts_at.isoformat(),
        "reason": "Annual checkup",
    }

    booked = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_token},
        json=payload,
    )

    assert booked.status_code == 201
    appointment = booked.json()
    assert appointment["doctor_name"] == "Bookable Doctor"
    assert appointment["patient_name"] == "Booking Patient"
    assert appointment["status"] == "pending"
    assert appointment["reason"] == "Annual checkup"

    listed = client.get(
        "/api/v1/appointments",
        headers={"Authorization": patient_token},
    )
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [appointment["id"]]

    duplicate = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_token},
        json=payload,
    )
    assert duplicate.status_code == 409


def test_only_patients_can_book_and_past_times_are_rejected(client: TestClient) -> None:
    doctor_id, admin_authorization, _ = _create_doctor(client)
    future_payload = {
        "doctor_id": doctor_id,
        "starts_at": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
    }

    forbidden = client.post(
        "/api/v1/appointments",
        headers={"Authorization": admin_authorization},
        json=future_payload,
    )
    assert forbidden.status_code == 403

    patient_token = _register_patient(client, "past.booking.patient@example.com")
    past = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_token},
        json={
            "doctor_id": doctor_id,
            "starts_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(),
        },
    )
    assert past.status_code == 422


def test_doctor_can_view_all_of_their_assigned_appointments(client: TestClient) -> None:
    doctor_id, _, doctor_token = _create_doctor(client)
    times = [
        (datetime.now(timezone.utc) + timedelta(days=days)).replace(
            minute=0, second=0, microsecond=0
        )
        for days in (2, 4)
    ]

    for index, starts_at in enumerate(times):
        patient_token = _register_patient(
            client,
            f"doctor.patient.{index}@example.com",
        )
        booked = client.post(
            "/api/v1/appointments",
            headers={"Authorization": patient_token},
            json={"doctor_id": doctor_id, "starts_at": starts_at.isoformat()},
        )
        assert booked.status_code == 201

    response = client.get(
        "/api/v1/appointments",
        headers={"Authorization": doctor_token},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert {item["doctor_name"] for item in response.json()} == {"Bookable Doctor"}


def test_staff_can_confirm_appointments_but_patients_and_doctors_cannot(
    client: TestClient,
) -> None:
    doctor_id, admin_authorization, doctor_authorization = _create_doctor(client)
    patient_authorization = _register_patient(
        client,
        "confirm.patient@example.com",
    )
    starts_at = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    booked = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_authorization},
        json={"doctor_id": doctor_id, "starts_at": starts_at},
    )
    assert booked.status_code == 201
    appointment_id = booked.json()["id"]
    confirm_url = f"/api/v1/appointments/{appointment_id}/confirm"

    patient_attempt = client.post(
        confirm_url,
        headers={"Authorization": patient_authorization},
    )
    assert patient_attempt.status_code == 403

    doctor_attempt = client.post(
        confirm_url,
        headers={"Authorization": doctor_authorization},
    )
    assert doctor_attempt.status_code == 403

    receptionist_created = client.post(
        "/api/v1/staff/receptionists",
        headers={"Authorization": admin_authorization},
        json={
            "username": "confirm_receptionist",
            "email": "confirm.receptionist@example.com",
            "full_name": "Confirm Receptionist",
            "password": "confirm-receptionist-password",
            "phone": "+1-555-0202",
        },
    )
    assert receptionist_created.status_code == 201
    receptionist_tokens = client.post(
        "/api/v1/auth/login",
        json={
            "email": "confirm.receptionist@example.com",
            "password": "confirm-receptionist-password",
        },
    ).json()
    receptionist_authorization = f"Bearer {receptionist_tokens['access_token']}"

    confirmed = client.post(
        confirm_url,
        headers={"Authorization": receptionist_authorization},
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "confirmed"

    duplicate_confirmation = client.post(
        confirm_url,
        headers={"Authorization": admin_authorization},
    )
    assert duplicate_confirmation.status_code == 409


def test_doctor_duration_and_buffer_set_minimum_start_spacing(
    client: TestClient,
) -> None:
    doctor_id, _, _ = _create_doctor(client)
    starts_at = (datetime.now(timezone.utc) + timedelta(days=5)).replace(
        minute=0, second=0, microsecond=0
    )
    first_patient = _register_patient(client, "gap.first@example.com")
    first_booking = client.post(
        "/api/v1/appointments",
        headers={"Authorization": first_patient},
        json={"doctor_id": doctor_id, "starts_at": starts_at.isoformat()},
    )
    assert first_booking.status_code == 201

    twenty_four_minute_patient = _register_patient(client, "gap.twentyfour@example.com")
    too_close = client.post(
        "/api/v1/appointments",
        headers={"Authorization": twenty_four_minute_patient},
        json={
            "doctor_id": doctor_id,
            "starts_at": (starts_at + timedelta(minutes=24)).isoformat(),
        },
    )
    assert too_close.status_code == 409
    assert "overlaps" in too_close.json()["detail"]

    twenty_five_minute_patient = _register_patient(client, "gap.twentyfive@example.com")
    valid_gap = client.post(
        "/api/v1/appointments",
        headers={"Authorization": twenty_five_minute_patient},
        json={
            "doctor_id": doctor_id,
            "starts_at": (starts_at + timedelta(minutes=25)).isoformat(),
        },
    )
    assert valid_gap.status_code == 201
    assert valid_gap.json()["duration_minutes"] == 15
    assert valid_gap.json()["buffer_minutes"] == 10


def test_patient_can_book_only_once_per_ist_calendar_day_across_doctors(
    client: TestClient,
) -> None:
    first_doctor_id, admin_authorization, _ = _create_doctor(client)
    second_doctor = client.post(
        "/api/v1/doctors",
        headers={"Authorization": admin_authorization},
        json={
            "username": "second_bookable_doctor",
            "email": "second.bookable.doctor@example.com",
            "full_name": "Second Bookable Doctor",
            "password": "second-bookable-password",
            "phone": "+1-555-0203",
            "specialization": "Neurology",
            "consultation_fee_minor": 7000,
            "workday_start_time": "00:00",
            "workday_end_time": "23:59",
            "currency_code": "INR",
        },
    )
    assert second_doctor.status_code == 201
    patient_authorization = _register_patient(
        client,
        "same.day.patient@example.com",
    )
    ist = timezone(timedelta(hours=5, minutes=30))
    clinic_date = datetime.now(ist).date() + timedelta(days=3)
    first_time = datetime.combine(clinic_date, time(1, 0), tzinfo=ist)
    same_day_different_utc_date = datetime.combine(
        clinic_date,
        time(22, 0),
        tzinfo=ist,
    )
    first_booking = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_authorization},
        json={
            "doctor_id": first_doctor_id,
            "starts_at": first_time.isoformat(),
        },
    )
    assert first_booking.status_code == 201

    same_day_booking = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_authorization},
        json={
            "doctor_id": second_doctor.json()["id"],
            "starts_at": same_day_different_utc_date.isoformat(),
        },
    )
    assert same_day_booking.status_code == 409
    assert "one appointment per day" in same_day_booking.json()["detail"]

    next_day_booking = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_authorization},
        json={
            "doctor_id": second_doctor.json()["id"],
            "starts_at": datetime.combine(
                clinic_date + timedelta(days=1),
                time(0, 30),
                tzinfo=ist,
            ).isoformat(),
        },
    )
    assert next_day_booking.status_code == 201


def test_staff_can_reject_pending_appointment_and_release_its_slot(
    client: TestClient,
) -> None:
    doctor_id, admin_authorization, doctor_authorization = _create_doctor(client)
    patient_authorization = _register_patient(
        client,
        "reject.patient@example.com",
    )
    starts_at = (datetime.now(timezone.utc) + timedelta(days=5)).replace(
        minute=0, second=0, microsecond=0
    )
    booking = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_authorization},
        json={"doctor_id": doctor_id, "starts_at": starts_at.isoformat()},
    )
    assert booking.status_code == 201
    appointment_id = booking.json()["id"]
    reject_url = f"/api/v1/appointments/{appointment_id}/reject"

    patient_attempt = client.post(
        reject_url,
        headers={"Authorization": patient_authorization},
    )
    assert patient_attempt.status_code == 403
    doctor_attempt = client.post(
        reject_url,
        headers={"Authorization": doctor_authorization},
    )
    assert doctor_attempt.status_code == 403

    rejected = client.post(
        reject_url,
        headers={"Authorization": admin_authorization},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

    patient_appointments = client.get(
        "/api/v1/appointments",
        headers={"Authorization": patient_authorization},
    )
    assert patient_appointments.json()[0]["status"] == "rejected"

    rebooked = client.post(
        "/api/v1/appointments",
        headers={"Authorization": patient_authorization},
        json={
            "doctor_id": doctor_id,
            "starts_at": (starts_at + timedelta(minutes=5)).isoformat(),
        },
    )
    assert rebooked.status_code == 201

    repeated_rejection = client.post(
        reject_url,
        headers={"Authorization": admin_authorization},
    )
    assert repeated_rejection.status_code == 409


def test_appointment_must_fit_doctors_configured_workday(client: TestClient) -> None:
    admin_tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "test-password-123"},
    ).json()
    admin_authorization = f"Bearer {admin_tokens['access_token']}"
    doctor_response = client.post(
        "/api/v1/doctors",
        headers={"Authorization": admin_authorization},
        json={
            "username": "hours_doctor",
            "email": "hours.doctor@example.com",
            "full_name": "Hours Doctor",
            "password": "hours-doctor-password",
            "phone": "+1-555-0204",
            "specialization": "Family Medicine",
            "consultation_fee_minor": 5000,
            "appointment_duration_minutes": 15,
            "appointment_buffer_minutes": 10,
            "workday_start_time": "09:00",
            "workday_end_time": "17:00",
            "currency_code": "INR",
        },
    )
    assert doctor_response.status_code == 201
    doctor_id = doctor_response.json()["id"]
    ist = timezone(timedelta(hours=5, minutes=30))
    clinic_date = datetime.now(ist).date() + timedelta(days=3)

    before_open_patient = _register_patient(client, "before.open@example.com")
    before_open = client.post(
        "/api/v1/appointments",
        headers={"Authorization": before_open_patient},
        json={
            "doctor_id": doctor_id,
            "starts_at": datetime.combine(
                clinic_date,
                time(8, 59),
                tzinfo=ist,
            ).isoformat(),
        },
    )
    assert before_open.status_code == 409
    assert "working hours" in before_open.json()["detail"]

    too_late_patient = _register_patient(client, "too.late@example.com")
    too_late = client.post(
        "/api/v1/appointments",
        headers={"Authorization": too_late_patient},
        json={
            "doctor_id": doctor_id,
            "starts_at": datetime.combine(
                clinic_date,
                time(16, 36),
                tzinfo=ist,
            ).isoformat(),
        },
    )
    assert too_late.status_code == 409
    assert "working hours" in too_late.json()["detail"]

    last_valid_patient = _register_patient(client, "last.valid@example.com")
    last_valid = client.post(
        "/api/v1/appointments",
        headers={"Authorization": last_valid_patient},
        json={
            "doctor_id": doctor_id,
            "starts_at": datetime.combine(
                clinic_date,
                time(16, 35),
                tzinfo=ist,
            ).isoformat(),
        },
    )
    assert last_valid.status_code == 201

    availability = client.get(
        f"/api/v1/doctors/{doctor_id}/availability",
        params={"date": clinic_date.isoformat()},
        headers={"Authorization": last_valid_patient},
    )
    assert availability.status_code == 200
    details = availability.json()
    assert details["workday_start_time"] == "09:00:00"
    assert details["workday_end_time"] == "17:00:00"
    assert details["booked_periods"] == [
        {"start_time": "16:35:00", "end_time": "17:00:00"}
    ]
    assert "patient_name" not in details
