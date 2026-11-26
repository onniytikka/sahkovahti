"""Fetches Nord Pool day-ahead prices for Finland from Elering's open API.

Elering (the Estonian grid operator) publishes Nord Pool prices for the
Baltic and Finnish areas without an API key.

Response shape (observed; the OpenAPI spec leaves the schema empty):
    {"success": true, "data": {"fi": [{"timestamp": 1795471200, "price": 17.06}, ...]}}
`timestamp` is the interval start in Unix seconds (UTC), `price` is EUR/MWh.
Since October 2025 the intervals are 15 minutes, so one day has 96 rows.
"""

from datetime import UTC, datetime
from decimal import Decimal

import requests
from sqlalchemy import select

from app.extensions import db
from app.models import Price
from app.services.times import as_utc

PRICE_URL = "https://dashboard.elering.ee/api/nps/price"
TIMEOUT_SECONDS = 10


def parse_prices(payload: dict, area: str) -> list[tuple[datetime, Decimal]]:
    """Turns an Elering response into (starts_at, price_eur_mwh) rows for one area."""
    if not payload.get("success"):
        raise ValueError("Elering reported an unsuccessful response")
    return [
        (
            datetime.fromtimestamp(entry["timestamp"], tz=UTC),
            # str() first so the float 17.06 doesn't become 17.0599999...
            Decimal(str(entry["price"])),
        )
        for entry in payload["data"].get(area, [])
    ]


def fetch_prices(
    start: datetime, end: datetime, area: str = "fi"
) -> list[tuple[datetime, Decimal]]:
    """Downloads prices for [start, end] from Elering. Both datetimes must be timezone-aware."""
    params = {
        "start": start.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "end": end.astimezone(UTC).isoformat().replace("+00:00", "Z"),
    }
    response = requests.get(PRICE_URL, params=params, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return parse_prices(response.json(), area)


def save_prices(rows: list[tuple[datetime, Decimal]], area: str = "fi") -> tuple[int, int]:
    """Inserts new prices and updates changed ones. Returns (inserted, updated).

    Rows already stored with the same price are left alone, so running the
    ingest twice for the same day creates no duplicates.
    """
    if not rows:
        return 0, 0

    times = [starts_at for starts_at, _ in rows]
    existing = db.session.scalars(
        select(Price).where(
            Price.area == area,
            Price.starts_at >= min(times),
            Price.starts_at <= max(times),
        )
    )
    by_start = {as_utc(price.starts_at): price for price in existing}

    inserted = updated = 0
    for starts_at, price_eur_mwh in rows:
        stored = by_start.get(as_utc(starts_at))
        if stored is None:
            db.session.add(Price(area=area, starts_at=starts_at, price_eur_mwh=price_eur_mwh))
            inserted += 1
        elif stored.price_eur_mwh != price_eur_mwh:
            stored.price_eur_mwh = price_eur_mwh
            stored.fetched_at = datetime.now(UTC)
            updated += 1

    db.session.commit()
    return inserted, updated
