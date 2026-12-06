import base64
import json
import secrets

import jwt
import pytest

from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================


def generate_payload():
    """
    Creates a valid JWT payload for testing.
    We can modify individual claims to test invalid tokens.
    """
    now = datetime.now(timezone.utc)

    return {
        "sub": "42",
        "iat": now,
        "exp": now + timedelta(minutes=30),
    }


def sign_token(payload):
    """
    Signs a custom payload using the application's signing key.
    This helps us create tokens with missing or invalid claims.
    """
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )


# ============================================================
# PART A — TOKEN GENERATION TESTS
# ============================================================


def test_create_access_token_returns_string():
    """
    Checks whether the generated access token is a string.
    The client needs a string token to make authenticated requests.
    """
    token = create_access_token(42)

    assert isinstance(token, str)


def test_access_token_has_three_segments():
    """
    Checks whether the JWT contains three non-empty parts.
    These parts represent the header, payload and signature.
    """
    token = create_access_token(42)

    parts = token.split(".")

    assert len(parts) == 3
    assert all(parts)


def test_decode_valid_access_token():
    """
    Creates a valid token and decodes it.
    Ensures that token generation and verification work together.
    """
    token = create_access_token(42)

    payload = decode_access_token(token)

    assert isinstance(payload, dict)
    assert payload["sub"] == "42"


def test_access_token_contains_required_claims():
    """
    Checks that the token contains all three required claims.
    Every token must identify its user, issue time and expiry time.
    """
    token = create_access_token(42)

    payload = decode_access_token(token)

    assert "sub" in payload
    assert "iat" in payload
    assert "exp" in payload


def test_access_token_subject_is_string():
    """
    Checks that the integer user ID is converted into a string.
    The JWT specification requires the subject to be a string.
    """
    token = create_access_token(42)

    payload = decode_access_token(token)

    assert isinstance(payload["sub"], str)
    assert payload["sub"] == "42"


def test_access_token_uses_configured_expiry():
    """
    Checks that the token lifetime comes from application settings.
    The difference between expiry and issue time must match it.
    """
    token = create_access_token(42)

    payload = decode_access_token(token)

    expected_lifetime = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    actual_lifetime = payload["exp"] - payload["iat"]

    assert actual_lifetime == expected_lifetime


def test_access_token_uses_configured_algorithm():
    """
    Checks that the token uses the configured signing algorithm.
    Our application only allows HS256 for JWT signing.
    """
    token = create_access_token(42)

    header = jwt.get_unverified_header(token)

    assert header["alg"] == settings.JWT_ALGORITHM


# ============================================================
# PART B — TOKEN VALIDATION AND SECURITY TESTS
# ============================================================


def test_decode_expired_token():
    """
    Creates a token that has already expired.
    Ensures that expired tokens cannot be used for authentication.
    """
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "42",
        "iat": now - timedelta(minutes=30),
        "exp": now - timedelta(minutes=1),
    }

    token = sign_token(payload)

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_decode_tampered_token():
    """
    Changes the user ID while keeping the original signature.
    Ensures that modified tokens fail signature verification.
    """
    token = create_access_token(42)

    header, encoded_payload, signature = token.split(".")

    padding = "=" * (-len(encoded_payload) % 4)

    decoded_payload = base64.urlsafe_b64decode(
        encoded_payload + padding
    )

    payload = json.loads(decoded_payload)

    payload["sub"] = "1"

    modified_json = json.dumps(
        payload,
        separators=(",", ":"),
    )

    modified_payload = (
        base64.urlsafe_b64encode(
            modified_json.encode("utf-8")
        )
        .decode("ascii")
        .rstrip("=")
    )

    tampered_token = (
        f"{header}.{modified_payload}.{signature}"
    )

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(tampered_token)


def test_decode_token_with_wrong_secret():
    """
    Generates a token using a different signing secret.
    Ensures that tokens signed with an unauthorized key are rejected.
    """
    wrong_secret = secrets.token_hex(32)

    token = jwt.encode(
        generate_payload(),
        wrong_secret,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_decode_token_missing_sub():
    """
    Creates a token without the subject claim.
    Ensures that tokens without a user identity are rejected.
    """
    payload = generate_payload()

    del payload["sub"]

    token = sign_token(payload)

    with pytest.raises(jwt.MissingRequiredClaimError) as exc:
        decode_access_token(token)

    assert exc.value.claim == "sub"


def test_decode_token_missing_exp():
    """
    Creates a token without an expiration time.
    Prevents the application from accepting tokens that never expire.
    """
    payload = generate_payload()

    del payload["exp"]

    token = sign_token(payload)

    with pytest.raises(jwt.MissingRequiredClaimError) as exc:
        decode_access_token(token)

    assert exc.value.claim == "exp"


def test_decode_token_missing_iat():
    """
    Creates a token without its issue time.
    Ensures that every accepted token contains an issuance timestamp.
    """
    payload = generate_payload()

    del payload["iat"]

    token = sign_token(payload)

    with pytest.raises(jwt.MissingRequiredClaimError) as exc:
        decode_access_token(token)

    assert exc.value.claim == "iat"


def test_decode_token_with_invalid_algorithm():
    """
    Signs a token using HS512 instead of HS256.
    Ensures that unsupported signing algorithms are rejected.
    """
    token = jwt.encode(
        generate_payload(),
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm="HS512",
    )

    with pytest.raises(jwt.InvalidAlgorithmError):
        decode_access_token(token)


def test_decode_token_with_invalid_subject_type():
    """
    Creates a token containing an integer subject.
    Ensures that the subject must follow the JWT string requirement.
    """
    payload = generate_payload()

    payload["sub"] = 42

    token = sign_token(payload)

    with pytest.raises(jwt.exceptions.InvalidSubjectError):
        decode_access_token(token)


def test_decode_malformed_token():
    """
    Passes a random string instead of a properly formatted JWT.
    Ensures that invalid token formats are rejected.
    """
    token = "invalid-token"

    with pytest.raises(jwt.DecodeError):
        decode_access_token(token)


def test_decode_token_with_future_iat():
    """
    Creates a token that claims to have been issued in the future.
    Ensures that tokens with future issue times are rejected.
    """
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "42",
        "iat": now + timedelta(minutes=10),
        "exp": now + timedelta(minutes=40),
    }

    token = sign_token(payload)

    with pytest.raises(jwt.ImmatureSignatureError):
        decode_access_token(token)


def test_decode_unsigned_token():
    """
    Creates a JWT without a cryptographic signature.
    Ensures that our application never accepts unsigned tokens.
    """
    token = jwt.encode(
        generate_payload(),
        key="",
        algorithm="none",
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


# ============================================================
# PART C — LOGIN INTEGRATION TEST HELPERS
# ============================================================


@pytest.fixture
def registered_user(client):
    """
    Registers a new user before running a login test.
    Generates a unique email to prevent duplicate email conflicts.
    """
    email = f"{secrets.token_hex(8)}@example.com"

    password = "StrongPassword123!"

    response = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 201

    return {
        "id": response.json()["id"],
        "email": email,
        "password": password,
    }


def login(client, email, password):
    """
    Sends login credentials using form data instead of JSON.
    OAuth2PasswordRequestForm expects username and password fields.
    """
    return client.post(
        "/auth/login",
        data={
            "username": email,
            "password": password,
        },
    )


# ============================================================
# PART D — LOGIN INTEGRATION TESTS
# ============================================================


def test_login_success(client, registered_user):
    """
    Logs in using a registered email and the correct password.
    Ensures that successful authentication returns HTTP 200 and a token.
    """
    response = login(
        client,
        registered_user["email"],
        registered_user["password"],
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["access_token"]


def test_login_returns_bearer_token_type(
    client,
    registered_user,
):
    """
    Checks the token type returned by the login endpoint.
    The client must receive bearer as the token type.
    """
    response = login(
        client,
        registered_user["email"],
        registered_user["password"],
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_token_identifies_correct_user(
    client,
    registered_user,
):
    """
    Decodes the access token returned after successful login.
    Ensures that the token belongs to the correct database user.
    """
    response = login(
        client,
        registered_user["email"],
        registered_user["password"],
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    payload = decode_access_token(token)

    assert payload["sub"] == str(registered_user["id"])


def test_login_wrong_password(client, registered_user):
    """
    Attempts to log in using a registered email and wrong password.
    Ensures that knowing an email alone is not enough to log in.
    """
    response = login(
        client,
        registered_user["email"],
        "WrongPassword123!",
    )

    assert response.status_code == 401

    assert response.json() == {
        "message": "Authentication failed",
        "code": 401,
        "details": "Invalid email or password",
    }


def test_login_unknown_email(client):
    """
    Attempts to log in using an email that is not registered.
    Ensures that unknown users cannot receive access tokens.
    """
    response = login(
        client,
        f"{secrets.token_hex(16)}@example.com",
        "StrongPassword123!",
    )

    assert response.status_code == 401

    assert response.json() == {
        "message": "Authentication failed",
        "code": 401,
        "details": "Invalid email or password",
    }


def test_login_failures_are_indistinguishable(
    client,
    registered_user,
):
    """
    Compares the response for an unknown email and wrong password.
    Ensures that attackers cannot identify registered email addresses
    simply by comparing login error responses.
    """
    wrong_password_response = login(
        client,
        registered_user["email"],
        "WrongPassword123!",
    )

    unknown_email_response = login(
        client,
        f"{secrets.token_hex(16)}@example.com",
        "WrongPassword123!",
    )

    assert wrong_password_response.status_code == 401
    assert unknown_email_response.status_code == 401

    assert (
        wrong_password_response.json()
        == unknown_email_response.json()
    )

    assert (
        wrong_password_response.headers["WWW-Authenticate"]
        == unknown_email_response.headers["WWW-Authenticate"]
        == "Bearer"
    )


def test_login_missing_username(client):
    """
    Sends a login request without the username field.
    Ensures that FastAPI rejects incomplete login form data.
    """
    response = client.post(
        "/auth/login",
        data={
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 422


def test_login_missing_password(client):
    """
    Sends a login request without the password field.
    Ensures that users cannot log in without providing a password.
    """
    response = client.post(
        "/auth/login",
        data={
            "username": "user@example.com",
        },
    )

    assert response.status_code == 422


def test_login_normalizes_email(client, registered_user):
    """
    Attempts login using uppercase email letters and extra spaces.
    Ensures login uses the same email normalization as registration.
    """
    email = f"  {registered_user['email'].upper()}  "

    response = login(
        client,
        email,
        registered_user["password"],
    )

    assert response.status_code == 200


def test_login_does_not_expose_sensitive_data(
    client,
    registered_user,
):
    """
    Checks that the login response contains only the required fields.
    Ensures passwords, password hashes and secrets are not exposed.
    """
    response = login(
        client,
        registered_user["email"],
        registered_user["password"],
    )

    assert response.status_code == 200

    response_data = response.json()

    assert set(response_data.keys()) == {
        "access_token",
        "token_type",
    }

    payload = decode_access_token(
        response_data["access_token"]
    )

    assert set(payload.keys()) == {
        "sub",
        "iat",
        "exp",
    }


def test_login_failure_does_not_return_token(
    client,
    registered_user,
):
    """
    Attempts login with an incorrect password.
    Ensures that failed authentication never returns an access token.
    """
    response = login(
        client,
        registered_user["email"],
        "WrongPassword123!",
    )

    assert response.status_code == 401
    assert "access_token" not in response.json()


def test_login_failure_contains_authentication_header(
    client,
):
    """
    Checks the HTTP header returned after failed authentication.
    Ensures the response contains WWW-Authenticate: Bearer.
    """
    response = login(
        client,
        f"{secrets.token_hex(16)}@example.com",
        "WrongPassword123!",
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


# ============================================================
# PART E — INACTIVE USER AND AUTHENTICATION SERVICE TESTS
# ============================================================


from unittest.mock import Mock, patch

from app.core.errors import InvalidCredentialsError
from app.core.security import hash_password
from app.modules.users.service import UserService


def test_authenticate_inactive_user():
    """
    Creates an inactive user with a valid password.
    Ensures that inactive accounts cannot successfully authenticate.
    """
    password = "StrongPassword123!"

    user = Mock()
    user.password_hash = hash_password(password)
    user.is_active = False

    repository = Mock()
    repository.get_user_by_email.return_value = user

    service = UserService(repository)

    with pytest.raises(InvalidCredentialsError):
        service.authenticate_user(
            "inactive@example.com",
            password,
        )


def test_authenticate_active_user():
    """
    Creates an active user with a valid password.
    Ensures that the service returns the correct authenticated user.
    """
    password = "StrongPassword123!"

    user = Mock()
    user.password_hash = hash_password(password)
    user.is_active = True

    repository = Mock()
    repository.get_user_by_email.return_value = user

    service = UserService(repository)

    result = service.authenticate_user(
        "active@example.com",
        password,
    )

    assert result is user


def test_unknown_user_performs_dummy_verification():
    """
    Checks that unknown users still trigger password verification.
    This helps reduce timing differences between failed login attempts.
    """
    repository = Mock()
    repository.get_user_by_email.return_value = None

    service = UserService(repository)

    with patch(
        "app.modules.users.service.verify_password"
    ) as mock_verify:

        with pytest.raises(InvalidCredentialsError):
            service.authenticate_user(
                "unknown@example.com",
                "WrongPassword123!",
            )

        mock_verify.assert_called_once()


def test_dummy_password_cannot_authenticate_unknown_user():
    """
    Simulates successful verification against the dummy password hash.
    Ensures that an unknown user is rejected even if verification passes.
    """
    repository = Mock()
    repository.get_user_by_email.return_value = None

    service = UserService(repository)

    with patch(
        "app.modules.users.service.verify_password",
        return_value=True,
    ):
        with pytest.raises(InvalidCredentialsError):
            service.authenticate_user(
                "unknown@example.com",
                "dummy-password",
            )


def test_wrong_password_rejected_by_service():
    """
    Creates an active user and submits an incorrect password.
    Ensures that the service rejects invalid passwords before login.
    """
    user = Mock()
    user.password_hash = hash_password("StrongPassword123!")
    user.is_active = True

    repository = Mock()
    repository.get_user_by_email.return_value = user

    service = UserService(repository)

    with pytest.raises(InvalidCredentialsError):
        service.authenticate_user(
            "user@example.com",
            "WrongPassword123!",
        )