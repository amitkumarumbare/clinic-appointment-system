"""Configure visit duration and buffer per doctor."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006_doctor_appointment_timing"
down_revision: Union[str, None] = "0005_appointments"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "doctor_profiles",
        sa.Column(
            "appointment_duration_minutes",
            sa.Integer(),
            server_default="15",
            nullable=False,
        ),
    )
    op.add_column(
        "doctor_profiles",
        sa.Column(
            "appointment_buffer_minutes",
            sa.Integer(),
            server_default="10",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_doctor_profiles_appointment_duration",
        "doctor_profiles",
        "appointment_duration_minutes BETWEEN 5 AND 240",
    )
    op.create_check_constraint(
        "ck_doctor_profiles_appointment_buffer",
        "doctor_profiles",
        "appointment_buffer_minutes BETWEEN 0 AND 120",
    )
    op.add_column(
        "appointments",
        sa.Column(
            "duration_minutes",
            sa.Integer(),
            server_default="15",
            nullable=False,
        ),
    )
    op.add_column(
        "appointments",
        sa.Column(
            "buffer_minutes",
            sa.Integer(),
            server_default="10",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("appointments", "buffer_minutes")
    op.drop_column("appointments", "duration_minutes")
    op.drop_constraint(
        "ck_doctor_profiles_appointment_buffer",
        "doctor_profiles",
        type_="check",
    )
    op.drop_constraint(
        "ck_doctor_profiles_appointment_duration",
        "doctor_profiles",
        type_="check",
    )
    op.drop_column("doctor_profiles", "appointment_buffer_minutes")
    op.drop_column("doctor_profiles", "appointment_duration_minutes")
