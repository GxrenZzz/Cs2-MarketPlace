import pytest
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from app.core import security
from app.core.security import (
    hash_password,
    needs_rehash,
    verify_password,
)


def test_hash_password_returns_string():

    password = "example-password"
    result = hash_password(password)

    assert isinstance(result, str)


def test_hash_password_uses_argon2id():
    password = "example-password"
    result = hash_password(password)

    assert result.startswith("$argon2id$")


def test_hash_password_is_not_plaintext():
    password = "example-password"
    result = hash_password(password)

    assert result != password


def test_same_password_produces_different_hashes():
    password = "example-password"

    hash_1 = hash_password(password)
    hash_2 = hash_password(password)

    assert hash_1 != hash_2


def test_verify_correct_password():
    # Verifies the original password against its generated hash.
    # Ensures valid credentials return True.

    password = "example-password"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True


def test_verify_incorrect_password():
    # Attempts verification using an incorrect password.
    # Ensures VerifyMismatchError is translated into False.

    password = "example-password"
    password_hash = hash_password(password)

    assert verify_password("wrong-password", password_hash) is False


def test_verify_invalid_hash():
    # Attempts verification against a clearly invalid hash.
    # Ensures InvalidHashError is translated into False.

    password = "example-password"
    invalid_hash = "invalid_hash"

    assert verify_password(password, invalid_hash) is False


def test_different_hashes_verify_same_password():
    # Generates two independent hashes from the same password.
    # Ensures both hashes successfully verify the original password.

    password = "example-password"

    hash_1 = hash_password(password)
    hash_2 = hash_password(password)

    assert verify_password(password, hash_1) is True
    assert verify_password(password, hash_2) is True


@pytest.fixture
def old_hasher():
    # Creates a legacy Argon2 configuration for testing.
    # Keeps the production hashing configuration unchanged.

    return PasswordHasher(
        memory_cost=19456,
        time_cost=2,
        parallelism=1,
    )


def test_current_hash_does_not_need_rehash():
    # Generates a hash using the current security configuration.
    # Ensures an up-to-date hash does not require rehashing.

    password = "example-password"
    password_hash = hash_password(password)

    assert needs_rehash(password_hash) is False


def test_old_hash_needs_rehash(old_hasher):
    # Generates a hash using the legacy configuration.
    # Ensures configuration differences are detected.

    password = "example-password"
    old_hash = old_hasher.hash(password)

    assert needs_rehash(old_hash) is True


def test_old_hash_can_still_be_verified(old_hasher):
    # Verifies a password hashed using older parameters.
    # Ensures backward compatibility during security upgrades.

    password = "example-password"
    old_hash = old_hasher.hash(password)

    assert verify_password(password, old_hash) is True


def test_rehash_upgrades_password_hash(old_hasher):
    # Simulates upgrading a password hash after successful verification.
    # Ensures the upgraded hash matches the current security policy.

    password = "example-password"
    old_hash = old_hasher.hash(password)

    assert verify_password(password, old_hash) is True
    assert needs_rehash(old_hash) is True

    new_hash = hash_password(password)

    assert new_hash != old_hash
    assert verify_password(password, new_hash) is True
    assert needs_rehash(new_hash) is False


def test_password_is_case_sensitive():
    # Verifies passwords with different capitalization.
    # Ensures passwords are not silently converted to lowercase.

    password = "DragonLore@123"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True
    assert verify_password(password.lower(), password_hash) is False


def test_unicode_password():
    # Hashes a password containing Unicode characters and an emoji.
    # Ensures UTF-8 password handling works correctly.

    password = "こんにちは🔐123"
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True


def test_password_whitespace_is_preserved():
    # Hashes a password containing leading and trailing spaces.
    # Ensures whitespace is not silently removed during verification.

    password = "  example-password  "
    password_hash = hash_password(password)

    assert verify_password(password, password_hash) is True
    assert verify_password(password.strip(), password_hash) is False


def test_unexpected_verification_error_propagates(monkeypatch):
    # Simulates an unexpected Argon2 verification failure.
    # Ensures operational failures are not silently converted into False.

    def mock_verify(self, password_hash, password):
        raise VerificationError("Simulated verification failure")

    monkeypatch.setattr(PasswordHasher, "verify", mock_verify)

    with pytest.raises(VerificationError):
        security.verify_password("example-password", "example-hash")


# Ensures the database stores an Argon2id hash, not plaintext.
# Confirms the stored hash correctly represents the submitted password.

# Ensures the database stores an Argon2id hash, not plaintext.
# Confirms the stored hash correctly represents the submitted password.
