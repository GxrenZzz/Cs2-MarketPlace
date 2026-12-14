from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings
from app.core.errors import DatabaseUnavailableError

engine = create_engine(settings.DATABASE_URL,echo=settings.DEBUG,hide_parameters=True)

# factory session configuration

SessionLocal = sessionmaker(
  bind=engine,
  autoflush=False,
  autocommit=False
  )

class Base(DeclarativeBase):
  pass


def _is_connection_error(exc: OperationalError) -> bool:
    if exc.connection_invalidated:
        return True

    sqlstate = getattr(exc.orig, "sqlstate", None)

    if sqlstate is not None and sqlstate.startswith("08"):
        return True

    if sqlstate in {"57P01", "57P02", "57P03"}:
        return True

    return sqlstate is None

def get_db():
    db = SessionLocal()

    try:
        yield db

    except OperationalError as exc:
        db.rollback()

        if _is_connection_error(exc):
            raise DatabaseUnavailableError() from exc
        raise

    finally:
        db.close()
