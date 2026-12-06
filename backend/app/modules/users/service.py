from .repository import SqlAlchemyUserRepository
from app.core.errors import DuplicateEmailError , InvalidCredentialsError
from .schemas import UserCreate
from .models import User
from app.core.security import hash_password
from app.core.security import verify_password

DUMMY_PASSWORD_HASH = hash_password("dummy-password")

class UserService:
  def __init__(self,repository:SqlAlchemyUserRepository) -> None:
    self.repository = repository

  def register_user(self,user:UserCreate) -> User :
    email = user.email.strip().lower() 

    if self.repository.get_user_by_email(email) is not None:
      raise DuplicateEmailError() 

    password_hash = hash_password(user.password)
    
    db_user = self.repository.create_user(
      email=email,
      password_hash=password_hash,
      role="user"
    )

    return db_user

  
  def authenticate_user(self , email : str ,password : str ) -> User:
    email = email.strip().lower()

    user = self.repository.get_user_by_email(email)

    if user is None:
      verify_password(password,DUMMY_PASSWORD_HASH)
      raise InvalidCredentialsError()

    if not verify_password(password, user.password_hash):
      raise InvalidCredentialsError()
    

    if not user.is_active:
      raise InvalidCredentialsError() 

    return user



    

