from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.ingest.elering import save_prices
from app.services.prices import prices_for_day
from app.services.times import finnish_today


@pytest.fixture
def seeded(app):
    # Finnish 2026-11-24 runs from 2026-11-23T22:00Z to 2026-11-24T22:00Z.
    rows = [
        (datetime(2026, 11, 23, 21, 45, tzinfo=UTC), Decimal("5.00")),  # previous day
        (datetime(2026, 11, 23, 22, 0, tzinfo=UTC), Decimal("17.06")),
        (datetime(2026, 11, 24, 21, 45, tzinfo=UTC), Decimal("23.40")),
        (datetime(2026, 11, 24, 22, 0, tzinfo=UTC), Decimal("9.00")),  # next day
    ]
    with app.app_context():
        save_prices(rows)


def test_prices_for_day_service_works_without_a_request(app, seeded):
    with app.app_context():
        rows = prices_for_day("fi", date(2026, 11, 24))

    assert [r.price_eur_mwh for r in rows] == [Decimal("17.06"), Decimal("23.40")]


def test_prices_returns_only_the_requested_finnish_day(client, seeded):
    response = client.get("/prices?date=2026-11-24")

    assert response.status_code == 200
    assert response.get_json() == {
        "area": "fi",
        "date": "2026-11-24",
        "prices": [
            {
                "area": "fi",
                "starts_at": "2026-11-23T22:00:00+00:00",
                "price_eur_mwh": 17.06,
                "price_c_kwh": 1.706,
            },
            {
                "area": "fi",
                "starts_at": "2026-11-24T21:45:00+00:00",
                "price_eur_mwh": 23.4,
                "price_c_kwh": 2.34,
            },
        ],
    }


def test_prices_returns_empty_list_for_day_without_data(client, seeded):
    response = client.get("/prices?date=2026-12-01")

    assert response.status_code == 200
    assert response.get_json()["prices"] == []


def test_prices_defaults_to_finnish_today(client):
    response = client.get("/prices")

    assert response.status_code == 200
    assert response.get_json()["date"] == finnish_today().isoformat()


@pytest.mark.parametrize("bad", ["24.11.2026", "2026-13-01", "tomorrow"])
def test_prices_rejects_invalid_date(client, bad):
    response = client.get(f"/prices?date={bad}")

    assert response.status_code == 400
    assert "YYYY-MM-DD" in response.get_json()["error"]
