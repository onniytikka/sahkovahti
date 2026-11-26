"""`flask ingest`: fetches today's and tomorrow's prices and stores them."""

from datetime import date, datetime, timedelta

import click
import requests
from flask import current_app
from flask.cli import with_appcontext

from app.ingest import elering
from app.services.times import finnish_day_bounds, finnish_today


def ingest_window(today: date) -> tuple[datetime, datetime]:
    """UTC start and end covering today and tomorrow as Finnish calendar days."""
    start, _ = finnish_day_bounds(today)
    _, day_after_tomorrow = finnish_day_bounds(today + timedelta(days=1))
    # Elering's end is inclusive; stop just before the next day's first interval.
    return start, day_after_tomorrow - timedelta(seconds=1)


@click.command("ingest")
@with_appcontext
def ingest_command():
    """Fetch today's and tomorrow's spot prices from Elering and store them."""
    area = current_app.config["PRICE_AREA"]
    start, end = ingest_window(finnish_today())
    try:
        rows = elering.fetch_prices(start, end, area)
    except (requests.RequestException, ValueError) as error:
        raise click.ClickException(f"Fetching prices failed: {error}") from error

    inserted, updated = elering.save_prices(rows, area)
    click.echo(f"{area}: {len(rows)} prices fetched, {inserted} inserted, {updated} updated")
