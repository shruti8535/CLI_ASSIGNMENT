from __future__ import annotations

from functools import lru_cache
from typing import Optional, Tuple, Dict

import os
from geopy.geocoders import Nominatim, OpenCage
from geopy.extra.rate_limiter import RateLimiter


class Geocoder:
    def __init__(self, country: Optional[str] = None, timeout: float = 5.0):
        self._country = country
        api_key = os.getenv("OPENCAGE_API_KEY")
        if api_key:
            self._geocoder = OpenCage(api_key=api_key, timeout=timeout)
        else:
            self._geocoder = Nominatim(user_agent="client-cli", timeout=timeout)
        # Be nice to OSM Nominatim; throttle & retry.
        self._geocode = RateLimiter(
            self._geocoder.geocode,
            min_delay_seconds=1.0,
            max_retries=2,
        )

    @lru_cache(maxsize=2048)
    def geocode(self, street: str, city: str, state: str, postcode: str) -> Optional[Tuple[float, float, Dict]]:
        query_parts = [street, city, state, postcode]
        if self._country:
            query_parts.append(self._country)
        query = ", ".join(p.strip() for p in query_parts if p and p.strip())
        location = self._geocode(query)
        if not location:
            return None
        # Return lat/lon + raw address dict for verification
        return location.latitude, location.longitude, getattr(location, "raw", {})


def address_matches(raw_addr: Dict, city: str, state: str, postcode: str) -> bool:
    # Compare available fields; tolerate variations.
    addr = raw_addr.get("address", {}) if "address" in raw_addr else raw_addr
    rp = (addr.get("postcode") or "").strip()
    rs = (addr.get("state") or addr.get("state_district") or "").strip()
    rc = (addr.get("city") or addr.get("town") or addr.get("village") or addr.get("suburb") or "").strip()

    def eq(a: str, b: str) -> bool:
        return a.strip().lower() == b.strip().lower() if a and b else True

    # Require postcode match when available; state/city best-effort.
    postcode_ok = True if not rp else rp == postcode.strip()
    state_ok = eq(rs, state)
    city_ok = True if not rc else eq(rc, city)
    return postcode_ok and state_ok and city_ok
