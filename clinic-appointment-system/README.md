# Clinic Appointment Management System

Single-clinic application scaffold.

## Stack
- Frontend: React 19, TypeScript, Vite, Material UI
- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Pydantic
- Database: MySQL 8
- Migrations: Alembic

## Prerequisites
- Node.js 22 LTS
- Python 3.12
- MySQL 8

## Start the backend (PowerShell)
```powershell
cd backend
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
# Set a strong JWT_SECRET_KEY and valid database credentials in .env.
alembic upgrade head
python -m app.cli create-admin --username clinicadmin --phone "+91-9876543210" --name "Clinic Admin"
uvicorn app.main:app --reload
```
Swagger: http://127.0.0.1:8000/docs

The API includes login/refresh/logout and authenticated current-user endpoints,
public patient registration at `/api/v1/auth/register` (which returns access and
refresh tokens), patient appointment requests at `/api/v1/appointments`, plus
paginated doctor and patient directories. Patients can register from the sign-in
page, book an active doctor at a future date and time, and see their requests.
Accounts sign in with a unique username; email is optional and mobile is
required. Existing accounts without a mobile number must add one before using
the clinic workspace. During that required setup, existing accounts can sign in
with their previous email address as a compatibility alias; new accounts should
sign in with their username.
Bookings reserve the selected doctor's visit duration plus their configured
buffer, and each patient may book once per clinic day (Asia/Kolkata). Doctors
default to a 15-minute visit plus a 10-minute buffer; super admins, receptionists, and
doctors adding a profile can configure visit length (5–240 minutes) and buffer
(0–120 minutes) per doctor. Appointment length and buffer are saved with each
booking so later doctor setting changes do not alter existing visits.
Each doctor also has required daily opening and closing times in IST (default
09:00–17:00); a requested visit and its buffer must fit inside those hours.
The patient booking form shows the selected doctor's hours, available start
times spaced by the configured visit duration, and already-unavailable periods
for the selected date. Conflicts include the visit duration and buffer. The
availability API exposes times only, not other patients' names or appointment
reasons.
Super admins and receptionists confirm pending appointments through
`POST /api/v1/appointments/{appointment_id}/confirm` or reject them through
`POST /api/v1/appointments/{appointment_id}/reject`. Rejected bookings release
their appointment time and the patient's daily booking limit. Doctors can view
appointments assigned to them and add doctor profiles; only super admins and
receptionists can edit doctor profiles or manage patients.
Super admins can create receptionist accounts from the Staff page. Doctors are
listed for authenticated users, while patient records are restricted to clinic
staff and the individual patient's own account. Profile updates are role-checked.
Refresh tokens are rotated and stored only as hashes. Public account creation
is limited to patient registration; the CLI creates only the first super-admin.

After applying migrations, the directory endpoints are available under
`/api/v1/doctors` and `/api/v1/patients`. Pagination uses `page` (default 1)
and `page_size` (default 20, maximum 100). Doctor fees use integer minor units
and an explicit ISO 4217 currency code.

## Start the frontend (another terminal)
```powershell
cd frontend
npm install
npm run dev
```
Frontend: http://localhost:5173

The frontend provides sign-in, a role-aware clinic overview, and API-connected
doctor, patient, and receptionist directories with create/edit forms where
permitted. It keeps access and
rotating refresh tokens in memory only. Set `VITE_API_URL` when the API is not
available at `http://127.0.0.1:8000/api/v1`. Create the first super-admin
through the backend CLI before signing in.

## Database
Run `database/init.sql` to create the database, user, and application tables. The
script records the schema at the current Alembic revision, so `alembic upgrade
head` remains safe to run afterward. Update `backend/.env` with matching database
credentials before starting the backend. User roles are `super_admin`,
`receptionist`, `doctor`, and `patient`.

This is an early implementation scaffold, not a complete production clinic
system. Scheduling availability management, appointment status updates, billing,
medical records, notifications, and production hardening remain planned.
