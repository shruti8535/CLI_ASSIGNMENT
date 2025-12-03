Client CSV Validator & Geocoder CLI

Overview
- Reads a CSV of client details, validates each row, verifies addresses, and fetches GEO coordinates.
- Outputs a CSV with invalid rows removed and lat/lon appended for residential and postal addresses.
- Plain Python implementation using `geopy` for geocoding; includes tests.

Installation
1) Create/activate a virtual environment (optional) and install deps:
   - `pip install -r requirements.txt`

Usage
- `python cli.py < input.csv`  
  Parses `input.csv` from STDIN and prints valid rows to STDOUT.

- `python cli.py input.csv > output.csv`  
  Parses `input.csv` and writes result to STDOUT (redirect to file).

- `python cli.py --help`  
  Prints help.

CLI Options
- `--workers N`   Number of concurrent geocode workers (default: 4).
- `--country CC`  Optional country code/name to bias geocoding (e.g., `AU`).
- `--timeout S`   Geocoding timeout in seconds (default: 5).

CSV Columns
Expected headers (case-insensitive; extra columns are ignored):
- `email`, `first_name`, `last_name`
- Residential: `residential_street`, `residential_city`, `residential_state`, `residential_postcode`
- Postal:      `postal_street`, `postal_city`, `postal_state`, `postal_postcode`

Output Columns
- Same as input plus: `residential_lat`, `residential_lon`, `postal_lat`, `postal_lon`.

Validation Rules (rows failing are dropped)
1. Email, first name, and last name must be non-blank; email must be syntactically valid.
2. Residential and postal addresses must have non-blank street, city, state, and postcode.
3. Location/postcode pair must be consistent with geocoding results (postcode/state must match if available).
4. GEO coordinates must be fetched successfully for both addresses.

Testing
- Run `pytest`.
- External API calls are mocked in tests.

Notes
- Uses OpenStreetMap Nominatim via `geopy` with rate limiting and retries.
- Includes LRU cache to reduce repeated geocode lookups.
