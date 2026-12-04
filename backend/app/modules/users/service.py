from .repository import SqlAlchemyUserRepository
from app.core.errors import DuplicateEmailError
from .schemas import UserCreate
from .models import User

class UserService:
  def __init__(self,repository:SqlAlchemyUserRepository) -> None:
    self.repository = repository

  def _hash_password(self, password: str) -> str:
    return "Dev-only_placeholder"

  def register_user(self,user:UserCreate) -> User :
    email = user.email.strip().lower() 


    if self.repository.get_user_by_email(email) is not None:
      raise DuplicateEmailError() 

    password_hash = self._hash_password(user.password)
    
    db_user = self.repository.create_user(
      email=email,
      password_hash=password_hash,
      role="user"
    )

    return db_user

  
