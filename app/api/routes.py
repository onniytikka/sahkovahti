"""HTTP endpoints."""

from datetime import date, timedelta

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text

from app.extensions import db
from app.services.prices import cheapest_hours, prices_for_day
from app.services.times import as_utc, finnish_today

api = Blueprint("api", __name__)

DATE_ERROR = "date must be in YYYY-MM-DD format"


def _requested_day() -> date | None:
    """?date=YYYY-MM-DD, Finnish today if missing, None if malformed."""
    raw_date = request.args.get("date")
    try:
        return date.fromisoformat(raw_date) if raw_date else finnish_today()
    except ValueError:
        return None


@api.get("/health")
def health():
    """Liveness + database check, used by Docker and monitoring."""
    try:
        db.session.execute(text("SELECT 1"))
        database = "ok"
    except Exception:  # any database failure means the service is unhealthy
        database = "unavailable"
    status = 200 if database == "ok" else 503
    return jsonify({"status": "ok" if status == 200 else "degraded", "database": database}), status


@api.get("/prices")
def prices():
    """All stored prices for one Finnish calendar day (?date=YYYY-MM-DD, default today)."""
    day = _requested_day()
    if day is None:
        return jsonify({"error": DATE_ERROR}), 400

    area = current_app.config["PRICE_AREA"]
    rows = prices_for_day(area, day)
    # An empty list is a normal answer: tomorrow's prices appear around 14:00.
    return jsonify({"area": area, "date": day.isoformat(), "prices": [p.to_dict() for p in rows]})


@api.get("/cheapest")
def cheapest():
    """Cheapest consecutive window of ?hours=1..24 on one Finnish day (?date=, default today)."""
    hours = request.args.get("hours", type=int)
    if hours is None or not 1 <= hours <= 24:
        return jsonify({"error": "hours must be a whole number from 1 to 24"}), 400
    day = _requested_day()
    if day is None:
        return jsonify({"error": DATE_ERROR}), 400

    area = current_app.config["PRICE_AREA"]
    result = cheapest_hours(area, day, hours)
    if result is None:
        return jsonify({"error": f"not enough prices stored for {day.isoformat()}"}), 404

    window, average = result
    starts_at = as_utc(window[0].starts_at)
    return jsonify(
        {
            "area": area,
            "date": day.isoformat(),
            "hours": hours,
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(hours=hours)).isoformat(),
            "average_eur_mwh": round(float(average), 2),
            "average_c_kwh": round(float(average) / 10, 3),
            "prices": [p.to_dict() for p in window],
        }
    )


# Next steps (built together, one at a time):
#   GET /metrics                      -> Prometheus metrics
#   POST /ask                         -> AI agent that answers using the endpoints above
