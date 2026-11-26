"""Configuration read from environment variables (12-factor style)."""

import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://sahkovahti:sahkovahti@localhost:5432/sahkovahti",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Price area used when fetching data. "fi" = Finland.
    PRICE_AREA = os.environ.get("PRICE_AREA", "fi")


class TestConfig(Config):
    TESTING = True
    # Tests default to an in-memory SQLite database so they run anywhere.
    # CI overrides this with a real PostgreSQL via TEST_DATABASE_URL.
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
