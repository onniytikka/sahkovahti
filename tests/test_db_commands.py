from sqlalchemy import inspect

from app import create_app
from app.config import TestConfig
from app.extensions import db


def test_factory_does_not_create_tables():
    app = create_app(TestConfig)

    with app.app_context():
        assert "prices" not in inspect(db.engine).get_table_names()


def test_init_db_creates_tables_and_is_safe_to_rerun():
    app = create_app(TestConfig)
    runner = app.test_cli_runner()

    first = runner.invoke(args=["init-db"])
    second = runner.invoke(args=["init-db"])

    assert first.exit_code == 0 and second.exit_code == 0
    with app.app_context():
        assert "prices" in inspect(db.engine).get_table_names()
        db.drop_all()
