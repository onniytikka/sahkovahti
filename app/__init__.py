"""Sähkövahti: Finnish spot electricity prices as a small REST service."""

from flask import Flask

from app.config import Config
from app.extensions import db


def create_app(config: type[Config] = Config) -> Flask:
    """Application factory: builds a configured Flask app.

    Using a factory instead of a global app lets tests create
    their own app with a separate configuration (e.g. a test database).
    """
    app = Flask(__name__)
    app.config.from_object(config)

    db.init_app(app)

    from app.api.routes import api

    app.register_blueprint(api)

    from app.db_commands import init_db_command
    from app.ingest.cli import ingest_command

    app.cli.add_command(init_db_command)
    app.cli.add_command(ingest_command)

    from app import models  # noqa: F401  (registers the models with SQLAlchemy)

    # Tables are created by `flask init-db`, not here: every gunicorn worker runs this
    # factory, and concurrent CREATE TABLE statements collide on PostgreSQL.
    return app
