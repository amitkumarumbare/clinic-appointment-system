"""Use usernames for login and require mobile for account access."""

import re
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0008_user_identity"
down_revision: Union[str, None] = "0007_doctor_working_hours"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _legacy_username(email: str | None, user_id: int, used: set[str]) -> str:
    local_part = (email or "").split("@", 1)[0].lower()
    base = re.sub(r"[^a-z0-9._-]+", "_", local_part).strip("._-") or f"user{user_id}"
    candidate = base[:64]
    suffix = 1
    while candidate in used:
        suffix_text = f"_{suffix}"
        candidate = f"{base[:64 - len(suffix_text)]}{suffix_text}"
        suffix += 1
    used.add(candidate)
    return candidate


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("phone", sa.String(length=32), nullable=True))

    users = sa.table(
        "users",
        sa.column("id", sa.Integer()),
        sa.column("email", sa.String(length=254)),
        sa.column("username", sa.String(length=64)),
        sa.column("phone", sa.String(length=32)),
    )
    doctors = sa.table(
        "doctor_profiles",
        sa.column("user_id", sa.Integer()),
        sa.column("phone", sa.String(length=32)),
    )
    patients = sa.table(
        "patient_profiles",
        sa.column("user_id", sa.Integer()),
        sa.column("phone", sa.String(length=32)),
    )
    connection = op.get_bind()
    used_usernames: set[str] = set()
    for user_id, email in connection.execute(
        sa.select(users.c.id, users.c.email)
    ).all():
        connection.execute(
            users.update()
            .where(users.c.id == user_id)
            .values(username=_legacy_username(email, user_id, used_usernames))
        )

    profile_phones = connection.execute(
        sa.select(users.c.id, doctors.c.phone, patients.c.phone)
        .outerjoin(doctors, doctors.c.user_id == users.c.id)
        .outerjoin(patients, patients.c.user_id == users.c.id)
    ).all()
    for user_id, doctor_phone, patient_phone in profile_phones:
        phone = (doctor_phone or patient_phone or "").strip()
        if phone:
            connection.execute(
                users.update().where(users.c.id == user_id).values(phone=phone)
            )

    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "username",
            existing_type=sa.String(length=64),
            nullable=False,
        )
        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=254),
            nullable=True,
        )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    with op.batch_alter_table("doctor_profiles") as batch_op:
        batch_op.drop_column("phone")
    with op.batch_alter_table("patient_profiles") as batch_op:
        batch_op.drop_column("phone")


def downgrade() -> None:
    op.add_column("doctor_profiles", sa.Column("phone", sa.String(length=32), nullable=True))
    op.add_column("patient_profiles", sa.Column("phone", sa.String(length=32), nullable=True))

    users = sa.table(
        "users",
        sa.column("id", sa.Integer()),
        sa.column("username", sa.String(length=64)),
        sa.column("email", sa.String(length=254)),
        sa.column("phone", sa.String(length=32)),
    )
    doctors = sa.table(
        "doctor_profiles",
        sa.column("user_id", sa.Integer()),
        sa.column("phone", sa.String(length=32)),
    )
    patients = sa.table(
        "patient_profiles",
        sa.column("user_id", sa.Integer()),
        sa.column("phone", sa.String(length=32)),
    )
    connection = op.get_bind()
    for user_id, phone in connection.execute(sa.select(users.c.id, users.c.phone)):
        if phone:
            connection.execute(
                doctors.update().where(doctors.c.user_id == user_id).values(phone=phone)
            )
            connection.execute(
                patients.update().where(patients.c.user_id == user_id).values(phone=phone)
            )

    existing_emails = {
        email for (email,) in connection.execute(sa.select(users.c.email)) if email
    }
    for user_id, username, email in connection.execute(
        sa.select(users.c.id, users.c.username, users.c.email)
    ):
        if email is None:
            candidate = f"legacy-{user_id}@missing.invalid"
            while candidate in existing_emails:
                candidate = f"legacy-{user_id}-{len(existing_emails)}@missing.invalid"
            connection.execute(
                users.update().where(users.c.id == user_id).values(email=candidate)
            )
            existing_emails.add(candidate)

    op.drop_index("ix_users_username", table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=254),
            nullable=False,
        )
        batch_op.drop_column("phone")
        batch_op.drop_column("username")
