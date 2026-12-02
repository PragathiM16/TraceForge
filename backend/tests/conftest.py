"""Test configuration: isolated SQLite database per test session."""
import os
import pathlib
import tempfile

_TMP = tempfile.mkdtemp(prefix="traceforge-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["GENERATED_ROOT"] = str(pathlib.Path(_TMP) / "generated")

import pytest  # noqa: E402

from app.database.session import SessionLocal, init_db  # noqa: E402


@pytest.fixture()
def db():
    init_db()
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


init_db()  # ensure tables exist before any test module imports the client
