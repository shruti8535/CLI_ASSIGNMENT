import csv
from io import StringIO
from unittest.mock import patch

from src.csv_processor import CSVProcessor, DEFAULT_HEADERS


def _rows_from_csv(text: str):
    fh = StringIO(text)
    return list(csv.DictReader(fh))


def test_processor_filters_and_appends_coords():
    sample = (
        "email,first_name,last_name,residential_street,residential_city,residential_state,residential_postcode,"
        "postal_street,postal_city,postal_state,postal_postcode\n"
        "john.doe@example.com,John,Doe,12-26 Argyle Street,Sydney,NSW,2000,12-26 Argyle Street,Sydney,NSW,2000\n"
    )
    rows = _rows_from_csv(sample)

    # Mock geocoding: return coords and matching address blob.
    def fake_geocode(street, city, state, postcode):
        return -33.8588938, 151.2075514, {
            "address": {"postcode": postcode, "city": city, "state": state}
        }

    proc = CSVProcessor(workers=1)
    with patch.object(proc.geocoder, "geocode", side_effect=fake_geocode):
        outputs, header = proc.process(rows)

    assert header == DEFAULT_HEADERS
    assert len(outputs) == 1
    out = outputs[0]
    assert out["residential_lat"] and out["residential_lon"]
    assert out["postal_lat"] and out["postal_lon"]


def test_processor_drops_invalid_rows():
    sample = (
        "email,first_name,last_name,residential_street,residential_city,residential_state,residential_postcode,"
        "postal_street,postal_city,postal_state,postal_postcode\n"
        ",John,Doe,12-26 Argyle Street,Sydney,NSW,2000,12-26 Argyle Street,Sydney,NSW,2000\n"
    )
    rows = _rows_from_csv(sample)
    proc = CSVProcessor(workers=1)

    outputs, _ = proc.process(rows)
    assert outputs == []

