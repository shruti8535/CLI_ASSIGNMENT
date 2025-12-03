from __future__ import annotations

import concurrent.futures
from typing import Dict, Iterable, List, Tuple, Optional

from .validators import validate_identity, validate_address_fields
from .geocoding import Geocoder, address_matches


DEFAULT_HEADERS = [
    "email",
    "first_name",
    "last_name",
    "residential_street",
    "residential_city",
    "residential_state",
    "residential_postcode",
    "residential_lat",
    "residential_lon",
    "postal_street",
    "postal_city",
    "postal_state",
    "postal_postcode",
    "postal_lat",
    "postal_lon",
]


class CSVProcessor:
    def __init__(self, workers: int = 4, country: Optional[str] = None, timeout: float = 5.0):
        self.workers = max(1, workers)
        self.geocoder = Geocoder(country=country, timeout=timeout)

    def process(self, reader: Iterable[Dict[str, str]], limit: Optional[int] = None) -> Tuple[List[Dict[str, str]], List[str]]:
        rows: List[Dict[str, str]] = []
        count = 0
        for raw in reader:
            normalized = self._normalize_keys(raw)
            rows.append(normalized)
            count += 1
            if limit is not None and count >= limit:
                break

        # Validate identity & address fields first, then geocode concurrently for performance.
        valid_base: List[Dict[str, str]] = []
        for r in rows:
            ok, _ = validate_identity(r.get("email"), r.get("first_name"), r.get("last_name"))
            if not ok:
                continue
            ok1, _ = validate_address_fields("residential", r)
            ok2, _ = validate_address_fields("postal", r)
            if not (ok1 and ok2):
                continue
            valid_base.append(r)

        def geocode_pair(row: Dict[str, str]) -> Optional[Dict[str, str]]:
            # Residential
            res = self.geocoder.geocode(
                row["residential_street"],
                row["residential_city"],
                row["residential_state"],
                row["residential_postcode"],
            )
            if not res:
                return None
            rlat, rlon, rraw = res
            if not address_matches(rraw, row["residential_city"], row["residential_state"], row["residential_postcode"]):
                return None

            # Postal
            pos = self.geocoder.geocode(
                row["postal_street"],
                row["postal_city"],
                row["postal_state"],
                row["postal_postcode"],
            )
            if not pos:
                return None
            plat, plon, praw = pos
            if not address_matches(praw, row["postal_city"], row["postal_state"], row["postal_postcode"]):
                return None

            out = dict(row)
            out["residential_lat"], out["residential_lon"] = f"{rlat:.7f}", f"{rlon:.7f}"
            out["postal_lat"], out["postal_lon"] = f"{plat:.7f}", f"{plon:.7f}"
            return out

        results: List[Dict[str, str]] = []
        if self.workers == 1:
            for r in valid_base:
                out = geocode_pair(r)
                if out:
                    results.append(out)
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.workers) as ex:
                futures = [ex.submit(geocode_pair, r) for r in valid_base]
                for fut in concurrent.futures.as_completed(futures):
                    try:
                        out = fut.result()
                        if out:
                            results.append(out)
                    except Exception:
                        # Skip rows that fail due to geocoding errors
                        continue

        return results, DEFAULT_HEADERS

    @staticmethod
    def _normalize_keys(row: Dict[str, str]) -> Dict[str, str]:
        # Normalize header keys to lower_snake case expected by processor.
        keymap = {
            "email": "email",
            "first_name": "first_name",
            "last_name": "last_name",
            # Original schema support
            "residential_street": "residential_street",
            "residential_city": "residential_city",
            "residential_state": "residential_state",
            "residential_postcode": "residential_postcode",
            "postal_street": "postal_street",
            "postal_city": "postal_city",
            "postal_state": "postal_state",
            "postal_postcode": "postal_postcode",
            # Provided schema mapping
            "residential_address_street": "residential_street",
            "residential_address_locality": "residential_city",
            "residential_address_state": "residential_state",
            "residential_address_postcode": "residential_postcode",
            "postal_address_street": "postal_street",
            "postal_address_locality": "postal_city",
            "postal_address_state": "postal_state",
            "postal_address_postcode": "postal_postcode",
        }

        normalized: Dict[str, str] = {}
        for k, v in row.items():
            kk = k.strip().lower().replace(" ", "_")
            if kk in keymap:
                normalized[keymap[kk]] = (v or "").strip()
        return normalized

    def process_iter(self, reader: Iterable[Dict[str, str]], limit: Optional[int] = None):
        """
        Yield validated rows with geocoded coordinates as they become available.
        Useful for streaming large inputs directly to a writer.
        """
        def geocode_pair(row: Dict[str, str]) -> Optional[Dict[str, str]]:
            res = self.geocoder.geocode(
                row["residential_street"],
                row["residential_city"],
                row["residential_state"],
                row["residential_postcode"],
            )
            if not res:
                return None
            rlat, rlon, rraw = res
            if not address_matches(rraw, row["residential_city"], row["residential_state"], row["residential_postcode"]):
                return None

            pos = self.geocoder.geocode(
                row["postal_street"],
                row["postal_city"],
                row["postal_state"],
                row["postal_postcode"],
            )
            if not pos:
                return None
            plat, plon, praw = pos
            if not address_matches(praw, row["postal_city"], row["postal_state"], row["postal_postcode"]):
                return None

            out = dict(row)
            out["residential_lat"], out["residential_lon"] = f"{rlat:.7f}", f"{rlon:.7f}"
            out["postal_lat"], out["postal_lon"] = f"{plat:.7f}", f"{plon:.7f}"
            return out

        backlog_limit = max(1, self.workers * 5)
        submitted: List[concurrent.futures.Future] = []
        count = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.workers) as ex:
            for raw in reader:
                if limit is not None and count >= limit:
                    break
                row = self._normalize_keys(raw)
                ok, _ = validate_identity(row.get("email"), row.get("first_name"), row.get("last_name"))
                if not ok:
                    continue
                ok1, _ = validate_address_fields("residential", row)
                ok2, _ = validate_address_fields("postal", row)
                if not (ok1 and ok2):
                    continue
                submitted.append(ex.submit(geocode_pair, row))
                count += 1

                while len(submitted) > backlog_limit:
                    fut = next(concurrent.futures.as_completed(submitted))
                    submitted.remove(fut)
                    try:
                        out = fut.result()
                        if out:
                            yield out
                    except Exception:
                        pass

            for fut in concurrent.futures.as_completed(submitted):
                try:
                    out = fut.result()
                    if out:
                        yield out
                except Exception:
                    pass
