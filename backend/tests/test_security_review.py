"""Week 3 Day 5 security regression tests using existing conftest fixtures."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest

from app.core.config import settings
from app.core.security import create_access_token


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def email():
    return f"security-{uuid4().hex}@example.com"


@pytest.mark.parametrize("state", ["deleted", "inactive"])
def test_existing_token_rejected_after_account_change(
    client, db_session, make_user, state
):
    user = make_user()
    token = create_access_token(user.id)
    assert client.get("/me", headers=headers(token)).status_code == 200
    if state == "deleted":
        db_session.delete(user)
    else:
        user.is_active = False
    db_session.commit()
    response = client.get("/me", headers=headers(token))
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize(
    "method,path", [("post", "/skins"), ("put", "/skins/1"), ("delete", "/skins/1")]
)
@pytest.mark.parametrize("change,expected", [("inactive", 401), ("demoted", 403)])
def test_admin_token_after_account_change(
    client, db_session, make_user, method, path, change, expected
):
    admin = make_user(role="admin")
    token = create_access_token(admin.id)
    if change == "inactive":
        admin.is_active = False
    else:
        admin.role = "user"
    db_session.commit()
    payload = {
        "name": "Security Test",
        "weapon": "AK-47",
        "rarity": "Covert",
        "collection": "Alpha",
        "price": 25.50,
        "min_float": 0.1,
        "max_float": 0.3,
    }
    kwargs = {"headers": headers(token)}
    if method != "delete":
        kwargs["json"] = payload
    response = getattr(client, method)(path, **kwargs)
    assert response.status_code == expected


@pytest.mark.parametrize("password", ["test123", "x" * 129])
def test_registration_validation_does_not_echo_password(client, password):
    response = client.post(
        "/auth/register", json={"email": email(), "password": password}
    )
    assert response.status_code == 422
    assert password not in response.text
    errors = response.json()["detail"]
    assert any(error["loc"][-1] == "password" for error in errors)
    assert all(set(error) == {"type", "loc", "msg"} for error in errors)


@pytest.mark.parametrize("password", ["x" * 8, "x" * 128, "密碼安全測試字符🙂"])
def test_password_policy_and_login_round_trip(client, password):
    address = email()
    response = client.post(
        "/auth/register", json={"email": address, "password": password}
    )
    assert response.status_code == 201
    assert "password" not in response.json()
    assert "password_hash" not in response.json()
    login = client.post("/auth/login", data={"username": address, "password": password})
    assert login.status_code == 200
    assert (
        client.get("/me", headers=headers(login.json()["access_token"])).status_code
        == 200
    )


def test_failed_login_responses_are_identical(client, make_user):
    active = make_user()
    inactive = make_user(is_active=False)
    cases = [
        (email(), "WrongPassword!123"),
        (active.email, "WrongPassword!123"),
        (inactive.email, "TestPassword!123"),
    ]
    responses = [
        client.post("/auth/login", data={"username": address, "password": password})
        for address, password in cases
    ]
    assert all(r.status_code == 401 for r in responses)
    assert all(r.headers.get("www-authenticate") == "Bearer" for r in responses)
    assert all(r.json() == responses[0].json() for r in responses)


@pytest.mark.parametrize(
    "kind", ["expired", "expires_now", "unsigned", "tampered", "invalid_subject"]
)
def test_invalid_tokens_rejected(client, make_user, kind):
    user = make_user()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "iat": now - timedelta(minutes=1),
        "exp": now + timedelta(minutes=5),
    }
    if kind == "expired":
        payload["exp"] = now - timedelta(seconds=1)
    elif kind == "expires_now":
        payload["exp"] = now
    elif kind == "invalid_subject":
        payload["sub"] = "not-an-integer"
    if kind == "unsigned":
        token = jwt.encode(payload, key="", algorithm="none")
    else:
        token = jwt.encode(
            payload,
            settings.JWT_SECRET_KEY.get_secret_value(),
            algorithm=settings.JWT_ALGORITHM,
        )
    if kind == "tampered":
        head, body, signature = token.split(".")
        signature = ("A" if signature[0] != "A" else "B") + signature[1:]
        token = ".".join((head, body, signature))
    assert client.get("/me", headers=headers(token)).status_code == 401


def test_authentication_does_not_log_credentials(client, caplog, capsys):
    address = email()
    password = "SecurityLogProbe!2026"
    with caplog.at_level("INFO"):
        assert (
            client.post(
                "/auth/register", json={"email": address, "password": password}
            ).status_code
            == 201
        )
        response = client.post(
            "/auth/login", data={"username": address, "password": password}
        )
        assert response.status_code == 200
        token = response.json()["access_token"]
        assert client.get("/me", headers=headers(token)).status_code == 200
        assert (
            client.post(
                "/auth/login",
                data={"username": address, "password": "WrongLogProbe!2026"},
            ).status_code
            == 401
        )
    captured = capsys.readouterr()
    output = caplog.text + captured.out + captured.err
    for secret in (password, token, "WrongLogProbe!2026"):
        assert secret not in output
