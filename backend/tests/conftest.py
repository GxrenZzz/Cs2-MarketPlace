
from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session

from alembic import command
from app.core.config import settings
from app.database import get_db
from app.main import app

from uuid import uuid4

from app.core.security import create_access_token, hash_password
from app.modules.users.models import User

@pytest.fixture
def make_user(db_session):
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

@pytest.fixture(scope="session")
def test_database_url():
    url = settings.TEST_DATABASE_URL

    if not url:
        raise RuntimeError("TEST_DATABASE_URL is not configured.")

    parsed_url = make_url(url)

    if parsed_url.database != "cs2_test":
        raise RuntimeError("Tests must exclusively use the cs2_test database.")

    return url

def _ensure_test_database(test_database_url:str) -> None:

    parsed_url = make_url(test_database_url)

    if parsed_url.database != "cs2_test":
        raise RuntimeError("Unsafe test database connection")
        
        
    maintainance_database_url = parsed_url.set(database="postgres")

    admin_engine = create_engine(
            maintainance_database_url,isolation_level="AUTOCOMMIT"
            )

    try:
        with admin_engine.connect() as connection:
            exists = connection.execute(
                text(
                    "SELECT 1 FROM pg_database "
                    "WHERE datname = :name"
                ),
                {"name": "cs2_test"}
            ).scalar()

            if exists is None:
                connection.execute(
                text("CREATE DATABASE cs2_test")
                )

    finally:
        admin_engine.dispose()

@pytest.fixture(scope="session")
def test_engine(test_database_url):

    _ensure_test_database(test_database_url)
    # creating engine 
    engine = create_engine(test_database_url)

    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("Select current_database()")
            ).scalar_one()

            if database_name != "cs2_test":
                raise RuntimeError("Unsafe test database connection")

        backend_dir = Path(__file__).resolve().parents[1]

        alembic_config = Config(str(backend_dir/"alembic.ini"))

        alembic_config.set_main_option(
            "script_location",
            str(backend_dir/"alembic")
        )

        alembic_config.attributes["database_url"] = test_database_url

        command.upgrade(alembic_config,"head")

        yield engine
    finally:
        engine.dispose()


def _truncate_tables(engine:Engine) -> None:
    with engine.begin() as connection:
        database_name = connection.execute(
            text("Select current_database()")
        ).scalar_one()

        if database_name != "cs2_test":
            raise RuntimeError("Unsafe test database connection")

        connection.execute(
            text("TRUNCATE TABLE listings, skins , users RESTART IDENTITY")
        )

@pytest.fixture(scope="function")
def clean_database(test_engine):

    _truncate_tables(test_engine)

    try:
        yield
    finally:
        _truncate_tables(test_engine)

@pytest.fixture(scope="function")
def db_session(test_engine,clean_database):

    session = Session(
        bind=test_engine,
        autoflush=False,
        autocommit=False
    )
    try:
        yield session
    finally:
        session.close()

@pytest.fixture(scope="function")
def client(test_engine,clean_database):

    def override_get_db():
        session = Session(
        bind=test_engine,
        autoflush=False,
        autocommit=False
    )

        try:
            yield session

        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db,None)

@pytest.fixture
def populated_catalogue(client, admin_headers):
    base_payload = {
        "price": 25.50,
        "min_float": 0.1,
        "max_float": 0.3
    }

    skins = [
        {
            "name": "Skin A",
            "weapon": "AK-47",
            "rarity": "Covert",
            "collection": "Alpha"
        },
        {
            "name": "Skin B",
            "weapon": "AK-47",
            "rarity": "Classified",
            "collection": "Bravo"
        },
        {
            "name": "Skin C",
            "weapon": "AWP",
            "rarity": "Covert",
            "collection": "Bravo"
        },
        {
            "name": "Skin D",
            "weapon": "AWP",
            "rarity": "Restricted",
            "collection": "Alpha"
        },
        {
            "name": "Skin E",
            "weapon": "Glock-18",
            "rarity": "Classified",
            "collection": "Alpha"
        },
    ]

    create_skins = []


    for skin in skins:

        payload = {**base_payload,**skin}

        response = client.post("/skins",json=payload,headers=admin_headers)

        assert response.status_code == 201

        create_skins.append(response.json())

    return create_skins