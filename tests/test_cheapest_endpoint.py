from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from app.ingest.elering import save_prices
from app.services.prices import cheapest_hours

# Finnish 2026-11-24 starts at 2026-11-23T22:00Z.
DAY_START = datetime(2026, 11, 23, 22, 0, tzinfo=UTC)


def store(app, prices, slot=timedelta(minutes=15)):
    rows = [(DAY_START + i * slot, Decimal(p)) for i, p in enumerate(prices)]
    with app.app_context():
        save_prices(rows)


@pytest.fixture
def quarter_hours(app):
    # Three hours of 15-minute prices; the cheapest full hour is the second one (avg 5).
    store(app, ["10", "10", "10", "10", "2", "4", "6", "8", "20", "20", "20", "20"])


def test_service_converts_hours_to_15_minute_slots(app, quarter_hours):
    with app.app_context():
        window, average = cheapest_hours("fi", date(2026, 11, 24), 1)

    assert [w.price_eur_mwh for w in window] == [Decimal(p) for p in ("2", "4", "6", "8")]
    assert average == Decimal("5")


def test_service_also_handles_hourly_prices(app):
    store(app, ["30", "10", "20"], slot=timedelta(hours=1))

    with app.app_context():
        window, average = cheapest_hours("fi", date(2026, 11, 24), 2)

    assert [w.price_eur_mwh for w in window] == [Decimal("10"), Decimal("20")]
    assert average == Decimal("15")


def test_cheapest_returns_window_with_times_and_average(client, quarter_hours):
    response = client.get("/cheapest?hours=1&date=2026-11-24")

    assert response.status_code == 200
    body = response.get_json()
    assert body["starts_at"] == "2026-11-23T23:00:00+00:00"
    assert body["ends_at"] == "2026-11-24T00:00:00+00:00"
    assert body["average_eur_mwh"] == 5.0
    assert body["average_c_kwh"] == 0.5
    assert len(body["prices"]) == 4


def test_cheapest_returns_404_when_day_has_too_few_prices(client, quarter_hours):
    response = client.get("/cheapest?hours=4&date=2026-11-24")

    assert response.status_code == 404


@pytest.mark.parametrize("bad", ["", "0", "25", "two", "1.5"])
def test_cheapest_rejects_invalid_hours(client, bad):
    response = client.get(f"/cheapest?hours={bad}")

    assert response.status_code == 400
    assert "hours" in response.get_json()["error"]


def test_cheapest_rejects_invalid_date(client):
    response = client.get("/cheapest?hours=2&date=24.11.2026")

    assert response.status_code == 400
