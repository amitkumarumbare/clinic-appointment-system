"""Restore the string roles defined by the database initialization schema.

Revision ID: 0004_string_user_roles
Revises: 0003_integer_user_roles
Create Date: 2026-12-24
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_string_user_roles"
down_revision: Union[str, None] = "0003_integer_user_roles"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ROLE_VALUES = {
    "super_admin",
    "receptionist",
    "doctor",
    "patient",
    "1",
    "2",
    "3",
    "4",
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


def _validate_roles(bind: sa.Connection, allowed: set[str]) -> None:
    values = bind.execute(
        sa.text("SELECT DISTINCT LOWER(CAST(role AS CHAR)) FROM users")
    ).scalars()
    unsupported = sorted({str(value) for value in values} - allowed)
    if unsupported:
        raise RuntimeError(
            "Cannot migrate unsupported user role values: "
            + ", ".join(unsupported)
            + ". Resolve these accounts before upgrading."
        )


def upgrade() -> None:
    bind = op.get_bind()
    _validate_roles(bind, ROLE_VALUES)
    _drop_role_check(bind)

    op.execute(
        sa.text(
            """
            UPDATE users
            SET role = CASE LOWER(CAST(role AS CHAR))
                WHEN 'super_admin' THEN 'super_admin'
                WHEN '1' THEN 'super_admin'
                WHEN 'receptionist' THEN 'receptionist'
                WHEN '4' THEN 'receptionist'
                WHEN 'doctor' THEN 'doctor'
                WHEN '2' THEN 'doctor'
                WHEN 'patient' THEN 'patient'
                WHEN '3' THEN 'patient'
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


def downgrade() -> None:
    bind = op.get_bind()
    _validate_roles(bind, {"super_admin", "receptionist", "doctor", "patient"})
    _drop_role_check(bind)

    op.execute(
        sa.text(
            """
            UPDATE users
            SET role = CASE LOWER(CAST(role AS CHAR))
                WHEN 'super_admin' THEN 1
                WHEN 'receptionist' THEN 4
                WHEN 'doctor' THEN 2
                WHEN 'patient' THEN 3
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
