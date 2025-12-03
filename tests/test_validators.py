from src.validators import validate_identity, validate_address_fields


def test_validate_identity_blank():
    ok, reason = validate_identity("", "John", "Doe")
    assert not ok and "blank" in reason


def test_validate_identity_email():
    ok, reason = validate_identity("john.doe@example.com", "John", "Doe")
    assert ok
    ok2, _ = validate_identity("bad@email", "John", "Doe")
    assert not ok2


def test_validate_address_fields():
    row = {
        "residential_street": "12-26 Argyle Street",
        "residential_city": "Sydney",
        "residential_state": "NSW",
        "residential_postcode": "2000",
    }
    ok, _ = validate_address_fields("residential", row)
    assert ok
    row["residential_city"] = ""
    ok2, _ = validate_address_fields("residential", row)
    assert not ok2

