from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db

from .repository import SqlAlchemyUserRepository
from .service import UserService


def get_user_service(db: Session = Depends(get_db)):
    repository = SqlAlchemyUserRepository(db)
    return UserService(repository)
