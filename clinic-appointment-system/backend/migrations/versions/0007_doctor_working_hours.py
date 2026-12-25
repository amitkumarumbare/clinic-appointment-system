"""Add daily working hours to doctor profiles."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007_doctor_working_hours"
down_revision: Union[str, None] = "0006_doctor_appointment_timing"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "doctor_profiles",
        sa.Column(
            "workday_start_time",
            sa.Time(),
            server_default="09:00:00",
            nullable=False,
        ),
    )
    op.add_column(
        "doctor_profiles",
        sa.Column(
            "workday_end_time",
            sa.Time(),
            server_default="17:00:00",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_doctor_profiles_workday_hours",
        "doctor_profiles",
        "workday_end_time > workday_start_time",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_doctor_profiles_workday_hours",
        "doctor_profiles",
        type_="check",
    )
    op.drop_column("doctor_profiles", "workday_end_time")
    op.drop_column("doctor_profiles", "workday_start_time")
