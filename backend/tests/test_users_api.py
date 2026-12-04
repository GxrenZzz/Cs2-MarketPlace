from datetime import datetime

import pytest


@pytest.fixture
def registration_payload():
    return {
        "email": "Test@x.com",
        "password": "example-password",
    }


@pytest.fixture
def registration_response(client, registration_payload):
    response = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert response.status_code == 201

    return response


# ============================================================
# BATCH A — SUCCESSFUL REGISTRATION
# ============================================================


def test_register_user_success(registration_response):
    assert registration_response.status_code == 201

    user = registration_response.json()

    assert user["id"] > 0

    created_at = datetime.fromisoformat(user["created_at"])

    assert created_at.utcoffset() is not None

    # Verifies that successful registration returns HTTP 201.
    # Ensures the database generates a valid user ID and
    # a timezone-aware creation timestamp.


def test_register_normalizes_email(registration_response):
    user = registration_response.json()

    assert user["email"] == "test@x.com"

    # Registers a user with a mixed-case email address.
    # Verifies that the service normalizes it to lowercase.


def test_register_default_role(registration_response):
    user = registration_response.json()

    assert user["role"] == "user"

    # Verifies that newly registered accounts receive
    # the standard user role assigned by the server.


def test_register_default_is_active(registration_response):
    user = registration_response.json()

    assert user["is_active"] is True

    # Verifies that newly registered accounts are active.
    # Confirms the database's default activation behaviour.


def test_register_response_excludes_credentials(registration_response):
    user = registration_response.json()

    assert "password" not in user
    assert "password_hash" not in user

    assert set(user.keys()) == {
        "id",
        "email",
        "role",
        "is_active",
        "created_at",
    }

    # Ensures that sensitive credentials are never included
    # in a successful registration response.
    # Verifies the complete public response contract.


# ============================================================
# BATCH B — VALIDATION AND CONFLICTS
# ============================================================


def test_register_duplicate_email(client, registration_payload):
    first = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert first.status_code == 201

    second = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert second.status_code == 409
    assert second.json()["message"] == "Duplicate Email"
    assert second.json()["code"] == 409

    # Registers the same email address twice.
    # Verifies that the service rejects duplicate registration
    # and returns the expected conflict error.


def test_register_email_case_insensitive(client, registration_payload):
    first = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert first.status_code == 201

    lowercase_payload = {
        **registration_payload,
        "email": "test@x.com",
    }

    second = client.post(
        "/auth/register",
        json=lowercase_payload,
    )

    assert second.status_code == 409
    assert second.json()["message"] == "Duplicate Email"

    # Registers mixed-case and lowercase versions of an email.
    # Verifies that email normalization prevents the creation
    # of duplicate accounts with different capitalization.


def test_register_invalid_email(client, registration_payload):
    registration_payload["email"] = "missing-at-sign"

    response = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "email"]
        and error["type"] == "value_error"
        for error in errors
    )

    # Submits an incorrectly formatted email address.
    # Verifies that Pydantic rejects the email and returns
    # the appropriate field-specific validation error.


def test_register_short_password(client, registration_payload):
    registration_payload["password"] = "a" * 7

    response = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "password"]
        and error["type"] == "string_too_short"
        for error in errors
    )

    # Submits a password one character below the minimum.
    # Verifies that the eight-character minimum password
    # length constraint is enforced.


def test_register_long_password(client, registration_payload):
    registration_payload["password"] = "a" * 129

    response = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "password"]
        and error["type"] == "string_too_long"
        for error in errors
    )

    # Submits a password one character above the maximum.
    # Verifies that the 128-character maximum password
    # length constraint is enforced.


def test_register_rejects_role(client, registration_payload):
    registration_payload["role"] = "admin"

    response = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "role"]
        and error["type"] == "extra_forbidden"
        for error in errors
    )

    # Attempts to create an administrator account through
    # public registration. Verifies that the request schema
    # prevents unauthorized role assignment.


def test_register_rejects_is_active(client, registration_payload):
    registration_payload["is_active"] = False

    response = client.post(
        "/auth/register",
        json=registration_payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", "is_active"]
        and error["type"] == "extra_forbidden"
        for error in errors
    )

    # Attempts to control account activation through registration.
    # Verifies that activation status remains server-controlled
    # and unauthorized request fields are rejected.