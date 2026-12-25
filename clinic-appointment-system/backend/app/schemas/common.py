from pydantic import Field


USERNAME_FIELD = Field(
    min_length=3,
    max_length=64,
    pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$",
)


def normalize_username(value: str) -> str:
    normalized = value.strip().lower()
    if not normalized:
        raise ValueError("Username is required")
    return normalized


def normalize_email(value: object) -> object:
    if value is None:
        return None
    normalized = str(value).strip().lower()
    return normalized or None


def normalize_required_phone(value: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError("Mobile number is required")
    return normalized
