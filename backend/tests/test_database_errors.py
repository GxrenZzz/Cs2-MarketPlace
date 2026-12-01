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
