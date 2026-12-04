import pytest

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from app.core.errors import DuplicateEmailError
from app.modules.users.models import User
from app.modules.users.repository import SqlAlchemyUserRepository
from app.core.security import verify_password


# ============================================================
# BATCH C — PERSISTENCE AND DATABASE INTEGRITY
# ============================================================


def test_user_is_persisted(client, db_session):
    payload = {
        "email": "Test@x.com",
        "password": "example-password",
    }

    response = client.post(
        "/auth/register",
        json=payload,
    )

    assert response.status_code == 201

    response_data = response.json()

    stmt = select(User).where(
        User.email == "test@x.com"
    )

    db_user = db_session.execute(
        stmt
    ).scalar_one_or_none()

    assert db_user is not None
    assert db_user.id == response_data["id"]
    assert db_user.email == "test@x.com"
    assert db_user.role == "user"
    assert db_user.is_active is True
    assert db_user.created_at is not None

    assert db_user.password_hash != payload["password"]

    assert db_user.password_hash.startswith("$argon2id$")

    assert verify_password(
        payload["password"],
        db_user.password_hash,
    ) is True
    assert db_user.password_hash != payload["password"]

    # Registers a user through the HTTP endpoint and retrieves
    # the persisted record directly from PostgreSQL.
    # Confirms database persistence and no plaintext password storage.


def test_user_email_unique_constraint(db_session):
    first_user = User(
        email="test@x.com",
        password_hash="test-placeholder",
    )

    db_session.add(first_user)
    db_session.commit()

    duplicate_user = User(
        email="test@x.com",
        password_hash="another-placeholder",
    )

    db_session.add(duplicate_user)

    with pytest.raises(IntegrityError) as exc:
        db_session.commit()

    db_session.rollback()

    assert exc.value.orig.diag.constraint_name == "uq_user_email"

    # Inserts duplicate emails directly into PostgreSQL,
    # bypassing the service and repository layers.
    # Verifies that the database UNIQUE constraint protects integrity.


def test_user_email_lowercase_constraint(db_session):
    db_user = User(
        email="Test@x.com",
        password_hash="test-placeholder",
    )

    db_session.add(db_user)

    with pytest.raises(IntegrityError) as exc:
        db_session.commit()

    db_session.rollback()

    assert (
        exc.value.orig.diag.constraint_name
        == "ck_user_email_lowercase"
    )

    # Attempts to persist an uppercase email directly.
    # Verifies that the database CHECK constraint enforces
    # lowercase email storage independently of the service.


def test_repository_duplicate_email(db_session):
    repository = SqlAlchemyUserRepository(db_session)

    repository.create_user(
        email="test@x.com",
        password_hash="test-placeholder",
        role="user",
    )

    with pytest.raises(DuplicateEmailError) as exc:
        repository.create_user(
            email="test@x.com",
            password_hash="another-placeholder",
            role="user",
        )

    assert exc.value.code == 409
    assert exc.value.message == "Duplicate Email"

    # Calls the repository directly to bypass the service's
    # duplicate email check. Verifies that IntegrityError
    # is correctly translated into DuplicateEmailError.


def test_repository_session_recovers_after_rollback(db_session):
    repository = SqlAlchemyUserRepository(db_session)

    first_user = repository.create_user(
        email="test@x.com",
        password_hash="test-placeholder",
        role="user",
    )

    assert first_user.id > 0

    with pytest.raises(DuplicateEmailError):
        repository.create_user(
            email="test@x.com",
            password_hash="duplicate-placeholder",
            role="user",
        )

    second_user = repository.create_user(
        email="another@x.com",
        password_hash="another-placeholder",
        role="user",
    )

    assert second_user.id > 0
    assert second_user.email == "another@x.com"

    stmt = select(func.count()).select_from(User)

    total_users = db_session.execute(stmt).scalar_one()

    assert total_users == 2

    # Triggers a failed database transaction through the repository.
    # Creates another user using the same session to verify rollback
    # restored session usability and preserved valid records.