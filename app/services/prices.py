"""Business logic: reading stored prices."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.extensions import db
from app.models import Price
from app.services.cheapest import cheapest_window
from app.services.times import as_utc, finnish_day_bounds


def prices_for_day(area: str, day: date) -> list[Price]:
    """Stored prices for one Finnish calendar day, oldest first."""
    start, end = finnish_day_bounds(day)
    return db.session.scalars(
        select(Price)
        .where(Price.area == area, Price.starts_at >= start, Price.starts_at < end)
        .order_by(Price.starts_at)
    ).all()


def cheapest_hours(area: str, day: date, hours: int) -> tuple[list[Price], Decimal] | None:
    """Cheapest consecutive `hours`-long stretch of one Finnish day.

    Returns the prices in that stretch and their average, or None if the day
    does not have enough prices yet. Slot length is read from the data, because
    Nord Pool moved from hourly to 15-minute prices in October 2025.
    """
    rows = prices_for_day(area, day)
    if len(rows) < 2:
        return None
    slot = as_utc(rows[1].starts_at) - as_utc(rows[0].starts_at)
    size = timedelta(hours=hours) // slot

    result = cheapest_window([row.price_eur_mwh for row in rows], size)
    if result is None:
        return None
    start, average = result
    return rows[start : start + size], average
