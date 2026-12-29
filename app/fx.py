import os
from datetime import date
from decimal import Decimal

import httpx

BASE_URL = os.getenv("FX_BASE_URL", "https://api.frankfurter.dev/v1")


class FXError(Exception):
    def __init__(self, code, status):
        super().__init__(code)
        self.code = code
        self.status = status


def get_rate(source: str, target: str, on: date | None = None):
    """Return (rate, rate_date)."""
    if source == target:
        return Decimal("1"), (on or date.today()).isoformat()

    url = f"{BASE_URL}/{on.isoformat() if on else 'latest'}"
    params = {"base": source, "symbols": target}

    for attempt in range(2):  # one retry
        try:
            response = httpx.get(url, params=params, timeout=5)
        except httpx.TimeoutException:
            error = FXError("UPSTREAM_TIMEOUT", 504)
            continue
        except httpx.HTTPError:
            error = FXError("UPSTREAM_UNREACHABLE", 502)
            continue

        if response.status_code >= 500:
            error = FXError("UPSTREAM_ERROR", 502)
            continue
        if response.status_code in (404, 422):
            raise FXError("RATE_NOT_AVAILABLE", 422)
        if response.status_code != 200:
            raise FXError("UPSTREAM_ERROR", 502)

        try:
            data = response.json(parse_float=Decimal, parse_int=Decimal)
            return data["rates"][target], data["date"]
        except (ValueError, KeyError, TypeError):
            raise FXError("UPSTREAM_BAD_RESPONSE", 502)

    raise error