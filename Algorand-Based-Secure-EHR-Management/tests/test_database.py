"""Database helper and repository tests; no live PostgreSQL service is required."""
from contextlib import contextmanager

import pytest

from database import connection as db_connection
from database import repositories


class FakeCursor:
    def __init__(self, row=(1,)):
        self.row = row
        self.executed = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.closed = True

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, cursor=None):
        self.fake_cursor = cursor or FakeCursor()
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self):
        return self.fake_cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


def test_connect_prefers_database_url(monkeypatch):
    calls = []
    monkeypatch.setenv("DATABASE_URL", "postgresql://ehr_app:secret@localhost/ehr_research")
    monkeypatch.setattr(
        db_connection.psycopg2,
        "connect",
        lambda *args, **kwargs: calls.append((args, kwargs)) or object(),
    )

    db_connection.connect()

    assert calls == [
        (("postgresql://ehr_app:secret@localhost/ehr_research",), {"connect_timeout": 5})
    ]


def test_connection_context_commits_and_closes_on_success(monkeypatch):
    fake = FakeConnection()
    monkeypatch.setattr(db_connection, "connect", lambda: fake)

    with db_connection.get_connection() as conn:
        assert conn is fake

    assert fake.committed is True
    assert fake.rolled_back is False
    assert fake.closed is True


def test_connection_context_rolls_back_and_closes_on_error(monkeypatch):
    fake = FakeConnection()
    monkeypatch.setattr(db_connection, "connect", lambda: fake)

    with pytest.raises(RuntimeError):
        with db_connection.get_connection():
            raise RuntimeError("synthetic database failure")

    assert fake.committed is False
    assert fake.rolled_back is True
    assert fake.closed is True


def test_check_database_runs_select_one(monkeypatch):
    fake_cursor = FakeCursor(row=(1,))
    fake = FakeConnection(cursor=fake_cursor)

    @contextmanager
    def fake_connection():
        yield fake

    monkeypatch.setattr(db_connection, "get_connection", fake_connection)

    assert db_connection.check_database() is True
    assert fake_cursor.executed == [("SELECT 1", None)]


def test_create_patient_record_uses_parameterized_query(monkeypatch):
    fake_cursor = FakeCursor(
        row=("PAT-TEST-001", "synthetic@example.invalid", "Synthetic Patient", "not_granted")
    )
    fake = FakeConnection(cursor=fake_cursor)

    @contextmanager
    def fake_connection():
        yield fake

    monkeypatch.setattr(repositories, "get_connection", fake_connection)

    result = repositories.create_patient_record(
        patient_id="PAT-TEST-001",
        email="synthetic@example.invalid",
        display_name="Synthetic Patient",
        password_salt="a" * 32,
        password_hash="b" * 64,
    )

    query, params = fake_cursor.executed[0]
    assert "INSERT INTO patients" in query
    assert "%s" in query
    assert params == (
        "PAT-TEST-001",
        "synthetic@example.invalid",
        "Synthetic Patient",
        "a" * 32,
        "b" * 64,
        "not_granted",
    )
    assert result["patient_id"] == "PAT-TEST-001"
    assert result["email"] == "synthetic@example.invalid"
