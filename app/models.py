"""Database models."""

from datetime import UTC, datetime

from app.extensions import db
from app.services.times import as_utc


class Price(db.Model):
    """One hourly (or 15-minute) spot price for one price area.

    The pair (area, starts_at) is unique, so fetching the same hours twice
    updates rows instead of creating duplicates.
    """

    __tablename__ = "prices"

    id = db.Column(db.Integer, primary_key=True)
    area = db.Column(db.String(8), nullable=False, index=True)
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    price_eur_mwh = db.Column(db.Numeric(10, 2), nullable=False)
    fetched_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    __table_args__ = (db.UniqueConstraint("area", "starts_at", name="uq_price_area_start"),)

    def to_dict(self) -> dict:
        return {
            "area": self.area,
            "starts_at": as_utc(self.starts_at).isoformat(),
            "price_eur_mwh": float(self.price_eur_mwh),
            # c/kWh is what Finnish consumers see on their bills (VAT not included)
            "price_c_kwh": round(float(self.price_eur_mwh) / 10, 3),
        }
