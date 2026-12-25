import argparse
import getpass
import re

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User, UserRole


def create_admin(username: str, phone: str, full_name: str, email: str | None) -> None:
    normalized_username = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", normalized_username):
        raise SystemExit("Username must be 3-64 letters, numbers, dots, underscores, or hyphens.")
    normalized_phone = phone.strip()
    if not normalized_phone:
        raise SystemExit("Mobile number is required.")
    normalized_email = (
        str(TypeAdapter(EmailStr).validate_python(email)).lower()
        if email and email.strip()
        else None
    )
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters.")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    with SessionLocal() as db:
        existing_admin = db.scalar(
            select(User).where(User.role == UserRole.SUPER_ADMIN)
        )
        if existing_admin is not None:
            raise SystemExit("A super admin already exists.")
        if db.scalar(select(User).where(User.username == normalized_username)) is not None:
            raise SystemExit("A user with this username already exists.")
        if normalized_email and db.scalar(
            select(User).where(User.email == normalized_email)
        ) is not None:
            raise SystemExit("A user with this email already exists.")

        db.add(
            User(
                username=normalized_username,
                email=normalized_email,
                phone=normalized_phone,
                full_name=full_name.strip(),
                password_hash=hash_password(password),
                role=UserRole.SUPER_ADMIN,
            )
        )
        db.commit()
    print(f"Super admin created: {normalized_username}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Clinic backend administration")
    commands = parser.add_subparsers(dest="command", required=True)
    admin_parser = commands.add_parser("create-admin", help="Create the first super admin")
    admin_parser.add_argument("--username", required=True)
    admin_parser.add_argument("--phone", required=True)
    admin_parser.add_argument("--email")
    admin_parser.add_argument("--name", required=True)
    args = parser.parse_args()

    if args.command == "create-admin":
        try:
            create_admin(args.username, args.phone, args.name, args.email)
        except ValidationError as error:
            raise SystemExit(f"Invalid email: {error}") from error


if __name__ == "__main__":
    main()
