import re
from typing import Dict, Tuple


_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)


def is_blank(value: str | None) -> bool:
    return value is None or value.strip() == ""


def validate_identity(email: str | None, first_name: str | None, last_name: str | None) -> Tuple[bool, str]:
    if is_blank(email) or is_blank(first_name) or is_blank(last_name):
        return False, "blank email/first/last name"
    if not _EMAIL_RE.match(email.strip()):
        return False, "invalid email"
    return True, ""


def validate_address_fields(prefix: str, row: Dict[str, str]) -> Tuple[bool, str]:
    street = row.get(f"{prefix}_street")
    city = row.get(f"{prefix}_city")
    state = row.get(f"{prefix}_state")
    postcode = row.get(f"{prefix}_postcode")

    parts = [street, city, state, postcode]
    if any(is_blank(p) for p in parts):
        return False, f"blank {prefix} address fields"

    return True, ""

