from datetime import UTC, date, datetime
from decimal import Decimal

import requests

from app.ingest import elering
from app.ingest.cli import ingest_window

ROWS = [
    (datetime(2026, 11, 23, 22, 0, tzinfo=UTC), Decimal("17.06")),
    (datetime(2026, 11, 23, 22, 15, tzinfo=UTC), Decimal("16.09")),
]


def test_ingest_window_covers_two_finnish_days_in_winter():
    start, end = ingest_window(date(2026, 11, 24))

    assert start == datetime(2026, 11, 23, 22, 0, tzinfo=UTC)
    assert end == datetime(2026, 11, 25, 21, 59, 59, tzinfo=UTC)


def test_ingest_window_handles_daylight_saving_change():
    # Finland moves from UTC+3 to UTC+2 on 2026-10-25, so that day lasts 25 hours.
    start, end = ingest_window(date(2026, 10, 25))

    assert start == datetime(2026, 10, 24, 21, 0, tzinfo=UTC)
    assert end == datetime(2026, 10, 26, 21, 59, 59, tzinfo=UTC)


def test_ingest_command_fetches_and_stores_prices(app, monkeypatch):
    monkeypatch.setattr(elering, "fetch_prices", lambda start, end, area: ROWS)

    result = app.test_cli_runner().invoke(args=["ingest"])

    assert result.exit_code == 0
    assert "fi: 2 prices fetched, 2 inserted, 0 updated" in result.output


def test_ingest_command_reports_fetch_failure(app, monkeypatch):
    def failing_fetch(start, end, area):
        raise requests.ConnectionError("network down")

    monkeypatch.setattr(elering, "fetch_prices", failing_fetch)

    result = app.test_cli_runner().invoke(args=["ingest"])

    assert result.exit_code == 1
    assert "Fetching prices failed: network down" in result.output
