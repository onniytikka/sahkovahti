"""`flask init-db`: creates missing tables, once, before the server starts."""

import click
from flask.cli import with_appcontext

from app.extensions import db


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create missing database tables (existing tables are left unchanged)."""
    db.create_all()
    click.echo("Database tables are ready.")
