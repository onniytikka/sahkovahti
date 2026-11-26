from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.extensions import db
from app.ingest import elering
from app.models import Price

# Trimmed copy of a real response (2026-11-23T22:00Z onwards).
SAMPLE = {
    "success": True,
    "data": {
        "ee": [{"timestamp": 1795471200, "price": 99.0}],
        "fi": [
            {"timestamp": 1795471200, "price": 17.06},
            {"timestamp": 1795472100, "price": 16.09},
        ],
    },
}


def test_parse_prices_returns_utc_times_and_exact_decimals():
    rows = elering.parse_prices(SAMPLE, "fi")

    assert rows == [
        (datetime(2026, 11, 23, 22, 0, tzinfo=UTC), Decimal("17.06")),
        (datetime(2026, 11, 23, 22, 15, tzinfo=UTC), Decimal("16.09")),
    ]


def test_parse_prices_returns_empty_list_for_missing_area():
    assert elering.parse_prices(SAMPLE, "lv") == []


def test_parse_prices_rejects_unsuccessful_response():
    with pytest.raises(ValueError):
        elering.parse_prices({"success": False, "data": {}}, "fi")


def test_fetch_prices_sends_utc_iso_params(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return SAMPLE

    def fake_get(url, params, timeout):
        captured["params"] = params
        return FakeResponse()

    monkeypatch.setattr(elering.requests, "get", fake_get)

    rows = elering.fetch_prices(
        datetime(2026, 11, 23, 22, tzinfo=UTC), datetime(2026, 11, 24, 22, tzinfo=UTC)
    )

    assert captured["params"] == {"start": "2026-11-23T22:00:00Z", "end": "2026-11-24T22:00:00Z"}
    assert len(rows) == 2


ROWS = [
    (datetime(2026, 11, 23, 22, 0, tzinfo=UTC), Decimal("17.06")),
    (datetime(2026, 11, 23, 22, 15, tzinfo=UTC), Decimal("16.09")),
]


def _stored_prices():
    return db.session.scalars(select(Price).order_by(Price.starts_at)).all()


def test_save_prices_inserts_new_rows(app):
    with app.app_context():
        assert elering.save_prices(ROWS) == (2, 0)
        assert [p.price_eur_mwh for p in _stored_prices()] == [Decimal("17.06"), Decimal("16.09")]


def test_save_prices_twice_creates_no_duplicates(app):
    with app.app_context():
        elering.save_prices(ROWS)

        assert elering.save_prices(ROWS) == (0, 0)
        assert len(_stored_prices()) == 2


def test_save_prices_updates_changed_price(app):
    with app.app_context():
        elering.save_prices(ROWS)
        corrected = [ROWS[0], (ROWS[1][0], Decimal("20.00"))]

        assert elering.save_prices(corrected) == (0, 1)
        assert _stored_prices()[1].price_eur_mwh == Decimal("20.00")


def test_save_prices_keeps_areas_separate(app):
    with app.app_context():
        elering.save_prices(ROWS, area="fi")

        assert elering.save_prices(ROWS, area="ee") == (2, 0)
        assert len(_stored_prices()) == 4


def test_save_prices_with_no_rows_does_nothing(app):
    with app.app_context():
        assert elering.save_prices([]) == (0, 0)
