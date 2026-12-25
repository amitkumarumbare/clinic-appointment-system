"""Store user roles as the integer codes used by the database schema.

Revision ID: 0003_integer_user_roles
Revises: 0002_directory_profiles
Create Date: 2026-12-24
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_integer_user_roles"
down_revision: Union[str, None] = "0002_directory_profiles"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ROLE_CODES = {
    "super_admin": 1,
    "admin": 1,
    "1": 1,
    "receptionist": 4,
    "4": 4,
    "doctor": 2,
    "2": 2,
    "patient": 3,
    "3": 3,
}


def _role_column(bind: sa.Connection) -> dict[str, object]:
    return next(
        column
        for column in sa.inspect(bind).get_columns("users")
        if column["name"] == "role"
    )


def _drop_role_check(bind: sa.Connection) -> None:
    checks = sa.inspect(bind).get_check_constraints("users")
    if any(check["name"] == "ck_users_role" for check in checks):
        op.drop_constraint("ck_users_role", "users", type_="check")


def _validate_roles(bind: sa.Connection) -> None:
    values = bind.execute(
        sa.text("SELECT DISTINCT LOWER(CAST(role AS CHAR)) FROM users")
    ).scalars()
    unsupported = sorted({str(value) for value in values} - ROLE_CODES.keys())
    if unsupported:
        raise RuntimeError(
            "Cannot migrate unsupported user role values: "
            + ", ".join(unsupported)
            + ". Resolve these accounts before upgrading."
        )


def upgrade() -> None:
    bind = op.get_bind()
    _validate_roles(bind)
    _drop_role_check(bind)

    op.execute(
        sa.text(
            """
            UPDATE users
            SET role = CASE LOWER(CAST(role AS CHAR))
                WHEN 'super_admin' THEN 1
                WHEN 'admin' THEN 1
                WHEN '1' THEN 1
                WHEN 'receptionist' THEN 4
                WHEN '4' THEN 4
                WHEN 'doctor' THEN 2
                WHEN '2' THEN 2
                WHEN 'patient' THEN 3
                WHEN '3' THEN 3
            END
            """
        )
    )

    column = _role_column(bind)
    op.alter_column(
        "users",
        "role",
        existing_type=column["type"],
        type_=sa.Integer(),
        existing_nullable=column["nullable"],
        existing_server_default=column.get("default"),
        server_default=sa.text("3"),
    )
    op.create_check_constraint("ck_users_role", "users", "role IN (1, 2, 3, 4)")


def downgrade() -> None:
    bind = op.get_bind()
    _drop_role_check(bind)
    op.execute(
        sa.text(
            """
            UPDATE users
            SET role = CASE CAST(role AS CHAR)
                WHEN '1' THEN 'super_admin'
                WHEN '2' THEN 'doctor'
                WHEN '3' THEN 'patient'
                WHEN '4' THEN 'receptionist'
            END
            """
        )
    )

    column = _role_column(bind)
    op.alter_column(
        "users",
        "role",
        existing_type=column["type"],
        type_=sa.String(length=20),
        existing_nullable=column["nullable"],
        existing_server_default=column.get("default"),
        server_default=None,
    )
    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('super_admin', 'receptionist', 'doctor', 'patient')",
    )
