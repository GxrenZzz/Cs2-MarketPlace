from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import DuplicateEmailError
from app.modules.users.models import User


class SqlAlchemyUserRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_user_by_email(self, user_email: str) -> User | None:
        stmt = select(User).where(User.email == user_email)

        response = self.session.execute(stmt).scalar_one_or_none()

        return response

    def create_user(self, email: str, password_hash: str, role: str = "user") -> User:

        db_user = User(email=email, password_hash=password_hash, role=role)

        try:
            self.session.add(db_user)
            self.session.commit()

        except IntegrityError as exc:
            self.session.rollback()
            if exc.orig.diag.constraint_name == "uq_user_email":
                raise DuplicateEmailError() from exc

            raise

        self.session.refresh(db_user)

        return db_user

    def get_user_by_id(self, user_id: int) -> User | None:
        stmt = select(User).where(User.id == user_id)

        response = self.session.execute(stmt).scalar_one_or_none()

        return response
