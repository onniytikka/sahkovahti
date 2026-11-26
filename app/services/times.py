"""Time helpers. Prices are stored in UTC, but people ask about Finnish calendar days."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

FINNISH_TIME = ZoneInfo("Europe/Helsinki")


def as_utc(moment: datetime) -> datetime:
    """Returns `moment` in UTC. Naive datetimes are assumed to already be UTC."""
    # SQLite drops the timezone when reading back; PostgreSQL keeps it.
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def finnish_day_bounds(day: date) -> tuple[datetime, datetime]:
    """UTC start (inclusive) and end (exclusive) of one Finnish calendar day.

    Finnish midnight is 22:00 or 21:00 UTC depending on daylight saving time,
    so the boundaries are computed in Helsinki time and converted afterwards.
    """
    start = datetime.combine(day, time(0), tzinfo=FINNISH_TIME)
    end = datetime.combine(day + timedelta(days=1), time(0), tzinfo=FINNISH_TIME)
    return start.astimezone(UTC), end.astimezone(UTC)


def finnish_today() -> date:
    return datetime.now(FINNISH_TIME).date()
