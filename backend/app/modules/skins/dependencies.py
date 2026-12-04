from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db

from .repository import SqlAlchemySkinRepository
from .service import SkinService


def get_skin_service(db : Session = Depends(get_db)):
    repository = SqlAlchemySkinRepository(db)
    return SkinService(repository)
  
