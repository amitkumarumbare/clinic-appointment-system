CREATE DATABASE IF NOT EXISTS clinic_appointment
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE clinic_appointment;

CREATE USER IF NOT EXISTS 'clinic_user'@'localhost'
  IDENTIFIED BY 'ChangeThis_StrongPassword';

GRANT ALL PRIVILEGES ON clinic_appointment.*
  TO 'clinic_user'@'localhost';

FLUSH PRIVILEGES;

CREATE TABLE IF NOT EXISTS users (
  id INT NOT NULL AUTO_INCREMENT,
  username VARCHAR(64) NOT NULL,
  email VARCHAR(254) NULL,
  phone VARCHAR(32) NULL,
  full_name VARCHAR(160) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_users PRIMARY KEY (id),
  CONSTRAINT ck_users_role
    CHECK (role IN ('super_admin', 'receptionist', 'doctor', 'patient')),
  UNIQUE KEY ix_users_username (username),
  UNIQUE KEY ix_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS refresh_sessions (
  id INT NOT NULL AUTO_INCREMENT,
  user_id INT NOT NULL,
  token_hash VARCHAR(64) NOT NULL,
  expires_at DATETIME NOT NULL,
  revoked_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_refresh_sessions PRIMARY KEY (id),
  CONSTRAINT fk_refresh_sessions_user_id_users
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  KEY ix_refresh_sessions_user_id (user_id),
  UNIQUE KEY ix_refresh_sessions_token_hash (token_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS doctor_profiles (
  id INT NOT NULL AUTO_INCREMENT,
  user_id INT NOT NULL,
  specialization VARCHAR(120) NOT NULL,
  consultation_fee_minor INT NOT NULL,
  appointment_duration_minutes INT NOT NULL DEFAULT 15,
  appointment_buffer_minutes INT NOT NULL DEFAULT 10,
  workday_start_time TIME NOT NULL DEFAULT '09:00:00',
  workday_end_time TIME NOT NULL DEFAULT '17:00:00',
  currency_code VARCHAR(3) NOT NULL,
  bio VARCHAR(1000) NULL,
  CONSTRAINT pk_doctor_profiles PRIMARY KEY (id),
  CONSTRAINT ck_doctor_profiles_fee_nonnegative
    CHECK (consultation_fee_minor >= 0),
  CONSTRAINT ck_doctor_profiles_appointment_duration
    CHECK (appointment_duration_minutes BETWEEN 5 AND 240),
  CONSTRAINT ck_doctor_profiles_appointment_buffer
    CHECK (appointment_buffer_minutes BETWEEN 0 AND 120),
  CONSTRAINT ck_doctor_profiles_workday_hours
    CHECK (workday_end_time > workday_start_time),
  CONSTRAINT fk_doctor_profiles_user_id_users
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  UNIQUE KEY ix_doctor_profiles_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS patient_profiles (
  id INT NOT NULL AUTO_INCREMENT,
  user_id INT NOT NULL,
  date_of_birth DATE NULL,
  CONSTRAINT pk_patient_profiles PRIMARY KEY (id),
  CONSTRAINT fk_patient_profiles_user_id_users
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  UNIQUE KEY ix_patient_profiles_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS appointments (
  id INT NOT NULL AUTO_INCREMENT,
  patient_id INT NOT NULL,
  doctor_id INT NOT NULL,
  starts_at DATETIME NOT NULL,
  duration_minutes INT NOT NULL DEFAULT 15,
  buffer_minutes INT NOT NULL DEFAULT 10,
  reason VARCHAR(1000) NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'pending',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_appointments PRIMARY KEY (id),
  CONSTRAINT fk_appointments_patient_id_patient_profiles
    FOREIGN KEY (patient_id) REFERENCES patient_profiles (id) ON DELETE CASCADE,
  CONSTRAINT fk_appointments_doctor_id_doctor_profiles
    FOREIGN KEY (doctor_id) REFERENCES doctor_profiles (id) ON DELETE CASCADE,
  CONSTRAINT uq_appointments_doctor_starts_at UNIQUE (doctor_id, starts_at),
  KEY ix_appointments_patient_id (patient_id),
  KEY ix_appointments_doctor_id (doctor_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS alembic_version (
  version_num VARCHAR(32) NOT NULL,
  CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO alembic_version (version_num)
SELECT '0008_user_identity'
WHERE NOT EXISTS (SELECT 1 FROM alembic_version);
