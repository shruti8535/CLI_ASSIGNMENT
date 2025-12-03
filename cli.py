import argparse
import csv
import sys
from typing import Optional

from dotenv import load_dotenv

from src.csv_processor import CSVProcessor, DEFAULT_HEADERS


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="cli",
        description="Validate client CSV rows, verify addresses, and append GEO coordinates.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Input CSV file. If omitted, reads from STDIN.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of concurrent geocode workers (default: 4)",
    )
    parser.add_argument(
        "--country",
        type=str,
        default=None,
        help="Optional country name or ISO code to bias geocoding (e.g., AU)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Geocoding timeout seconds (default: 5)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Process only the first N data rows (useful for samples)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default=None,
        help="Optional output CSV file path; defaults to STDOUT",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Stream rows to output as they are geocoded",
    )
    return parser.parse_args(argv)


def _open_input(path: Optional[str]):
    if path:
        return open(path, "r", newline="", encoding="utf-8")
    # Use STDIN
    return sys.stdin


def main():
    # Load environment variables from .env if present
    try:
        load_dotenv()
    except Exception:
        pass
    args = parse_args()
    processor = CSVProcessor(
        workers=args.workers,
        country=args.country,
        timeout=args.timeout,
    )

    with _open_input(args.input) as fh:
        reader = csv.DictReader(fh)
        if args.stream and args.output:
            # Write header first, then stream rows as they complete
            with open(args.output, "w", newline="", encoding="utf-8") as out:
                writer = csv.DictWriter(out, fieldnames=DEFAULT_HEADERS)
                writer.writeheader()
                out.flush()
                for row in processor.process_iter(reader, limit=args.limit):
                    writer.writerow(row)
                    out.flush()
            return
        else:
            output_rows, header = processor.process(reader, limit=args.limit)

    if args.output:
        with open(args.output, "w", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, fieldnames=header or DEFAULT_HEADERS)
            writer.writeheader()
            for row in output_rows:
                writer.writerow(row)
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=header or DEFAULT_HEADERS)
        writer.writeheader()
        for row in output_rows:
            writer.writerow(row)


if __name__ == "__main__":
    main()
