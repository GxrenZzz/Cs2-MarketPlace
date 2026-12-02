from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app import database
from app.main import app


def test_database_unavailable_returns_503(monkeypatch):
    session = MagicMock(spec=Session)
    session.scalars.side_effect = OperationalError(
        None, None, ConnectionError("Connection lost"), connection_invalidated=True
    )
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    with TestClient(app) as client:
        response = client.get("/skins")

    assert response.status_code == 503
    assert response.json() == {
        "message": "Database Unavailable",
        "code": 503,
        "details": "The database is temporarily unavailable.",
    }
    session.rollback.assert_called_once_with()
    session.close.assert_called_once_with()


def test_database_count_failure_returns_503(monkeypatch):
    session = MagicMock(spec=Session)

    session.execute.side_effect = OperationalError(
        None,
        None,
        ConnectionError("Database connection lost"),
        connection_invalidated=True
    )

    monkeypatch.setattr(
        database,
        "SessionLocal",
        lambda: session
    )

    with TestClient(app) as client:
        response = client.get("/skins")

    assert response.status_code == 503

    assert response.json() == {
        "message": "Database Unavailable",
        "code": 503,
        "details": "The database is temporarily unavailable."
    }

    session.execute.assert_called_once()
    session.scalars.assert_not_called()
    session.rollback.assert_called_once_with()
    session.close.assert_called_once_with()

"""
The test is conclude the working of operational error
Assertion	                                            Purpose
Status code 503	                                Correct HTTP error handling
Exact JSON response	                            Consistent error contract
execute.assert_called_once()	                  Count query was attempted
scalars.assert_not_called()	                    Record retrieval stops after failure
rollback.assert_called_once_with()	            Transaction cleanup
close.assert_called_once_with()	                Session cleanup
"""


def test_database_recovery_after_failure(monkeypatch, test_engine):
    failed_session = MagicMock(spec=Session)

    failed_session.execute.side_effect = OperationalError(
        None,
        None,
        ConnectionError("Database connection lost"),
        connection_invalidated=True
    )

    with TestClient(app) as client:
        with monkeypatch.context() as patch:
            patch.setattr(
                database,
                "SessionLocal",
                lambda: failed_session
            )

            response = client.get("/skins")

            assert response.status_code == 503

        monkeypatch.setattr(
            database,
            "SessionLocal",
            lambda: Session(bind=test_engine)
        )

        response = client.get("/skins")

        assert response.status_code == 200

        data = response.json()

        assert "items" in data
        assert "total" in data
        assert data["limit"] == 20
        assert data["offset"] == 0

    failed_session.rollback.assert_called_once_with()
    failed_session.close.assert_called_once_with()

"""
The assertion if for
--> Get/skin -> Failed - Server Crashed
--> Failed session cleaned up
--> Restore Healthy db acess
--> Request 2 (Get/skin) 200 OK
"""
