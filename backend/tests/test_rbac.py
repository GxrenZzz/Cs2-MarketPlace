from uuid import uuid4

import pytest

from app.core.security import create_access_token, hash_password
from app.modules.users.models import User


# ============================================================
# Fixtures and helpers
# ============================================================


@pytest.fixture
def make_user(db_session):
    """Create a database user with the requested role and status."""

    def create(role="user", is_active=True):
        user = User(
            email=f"rbac-{uuid4().hex}@example.com",
            password_hash=hash_password("TestPassword!123"),
            role=role,
            is_active=is_active,
        )

        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        return user

    return create


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(make_user):
    return bearer(create_access_token(make_user("admin").id))


@pytest.fixture
def user_headers(make_user):
    return bearer(create_access_token(make_user("user").id))


@pytest.fixture
def skin_payload():
    return {
        "name": "RBAC Test Skin",
        "weapon": "AK-47",
        "rarity": "Covert",
        "min_float": 0.1,
        "max_float": 0.3,
        "price": 25.50,
        "collection": "Alpha",
    }


@pytest.fixture
def skin_update_payload(skin_payload):
    return {
        **skin_payload,
        "price": 50.00,
    }


# ============================================================
# RBAC matrix tests
# ============================================================


@pytest.mark.parametrize(
    "method, detail, expected",
    [
        ("GET", False, (200, 200, 200)),
        ("GET", True, (200, 200, 200)),
        ("POST", False, (401, 403, 201)),
        ("PUT", True, (401, 403, 200)),
        ("DELETE", True, (401, 403, 204)),
    ],
    ids=["list", "detail", "create", "update", "delete"],
)
@pytest.mark.parametrize("actor", ["anonymous", "user", "admin"])
def test_skin_rbac_matrix(
    client,
    admin_headers,
    user_headers,
    skin_payload,
    skin_update_payload,
    method,
    detail,
    expected,
    actor,
):
    # Test all five skin endpoints against three access levels.
    # Verify authentication and authorization using real JWTs
    # and database users without overriding security dependencies.

    url = "/skins"

    if detail:
        created = client.post(
            url,
            json=skin_payload,
            headers=admin_headers,
        )

        assert created.status_code == 201, created.text

        url += f"/{created.json()['id']}"

    headers = {
        "anonymous": {},
        "user": user_headers,
        "admin": admin_headers,
    }[actor]

    kwargs = {"headers": headers}

    if method == "POST":
        kwargs["json"] = skin_payload

    elif method == "PUT":
        kwargs["json"] = skin_update_payload

    response = client.request(method, url, **kwargs)

    actor_index = ["anonymous", "user", "admin"].index(actor)

    assert response.status_code == expected[actor_index], response.text

    if response.status_code == 401:
        assert response.headers.get("WWW-Authenticate") == "Bearer"

    if response.status_code == 204:
        assert response.content == b""


# ============================================================
# Current user profile tests
# ============================================================


@pytest.mark.parametrize("role", ["user", "admin"])
def test_me_returns_own_profile(client, make_user, role):
    # Verify that both roles can retrieve their own profile.
    # Ensure that the returned identity is correct and that
    # sensitive password information is never exposed.

    user = make_user(role)

    response = client.get(
        str(client.app.url_path_for("get_me")),
        headers=bearer(create_access_token(user.id)),
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["id"] == user.id
    assert data["email"] == user.email
    assert data["role"] == role
    assert data["is_active"] is True
    assert "password_hash" not in data
    assert "password" not in data