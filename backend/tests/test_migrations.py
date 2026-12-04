from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from alembic import command


def test_database_isolation(db_session):
    database_name = db_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert database_name == "cs2_test"

    skin_count = db_session.execute(
        text("SELECT COUNT(*) FROM skins")
    ).scalar_one()

    listing_count = db_session.execute(
        text("SELECT COUNT(*) FROM listings")
    ).scalar_one()

    assert skin_count == 0
    assert listing_count == 0

"""To verify db isolation """

def test_database_migration_state(db_session):
    backend_dir = Path(__file__).resolve().parents[1]

    alembic_config = Config(
        str(backend_dir / "alembic.ini")
    )

    alembic_config.set_main_option(
        "script_location",
        str(backend_dir / "alembic")
    )

    script = ScriptDirectory.from_config(alembic_config)

    expected_revision = script.get_current_head()

    actual_revision = db_session.execute(
        text("SELECT version_num FROM alembic_version")
    ).scalar_one()

    assert actual_revision == expected_revision


"""
Assertion order to verify for Alembic Migration
Initial Schema b34xxxxxxx --> collection migration --> excpected revision and actual revision both must be same
"""

def test_migration_downgrade_upgrade(
    test_engine,
    test_database_url,
    clean_database
):
    with test_engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        assert database_name == "cs2_test"

    backend_dir = Path(__file__).resolve().parents[1]

    alembic_config = Config(
        str(backend_dir / "alembic.ini")
    )

    alembic_config.set_main_option(
        "script_location",
        str(backend_dir / "alembic")
    )

    alembic_config.attributes["database_url"] = (
        test_database_url
    )

    try:
        command.downgrade(
            alembic_config,
            "b36440dbf8bf"
        )

        columns = {
            column["name"]
            for column in inspect(test_engine).get_columns("skins")
        }

        assert "collection" not in columns

    finally:
        command.upgrade(alembic_config, "head")

    columns = {
        column["name"]
        for column in inspect(test_engine).get_columns("skins")
    }

    assert "collection" in columns

"""
What this test verifies
Operation	                       Expected behavior
Database safety check	           Connected to cs2_test
Downgrade	                       Executes successfully
Schema inspection	               Collection column absent
Upgrade	                         Executes successfully
Schema inspection	               Collection column restored
Fixture cleanup	                 Test tables cleaned

why try..finally?
Even if an assertion fails inside the try block, Python attempts to restore the database to its latest migration revision.

Without this protection, a failed test could leave the database on an outdated schema and cause subsequent tests to fail.
"""
