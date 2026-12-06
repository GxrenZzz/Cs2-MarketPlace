from fastapi import APIRouter , Depends , status , HTTPException
from .service import UserService
from .dependencies import get_user_service
from .schemas import UserRead , UserCreate , Token
from fastapi.security import OAuth2PasswordRequestForm
from app.core.security import create_access_token

users_router = APIRouter() 


@users_router.post("/auth/register",response_model=UserRead,status_code=status.HTTP_201_CREATED)
def register_user(
  user : UserCreate,
  service : UserService = Depends(get_user_service)
):
  return service.register_user(user)

@users_router.post("/auth/login",response_model=Token ,status_code=status.HTTP_200_OK)
def login_user(
  form_data: OAuth2PasswordRequestForm = Depends(),
  service : UserService = Depends(get_user_service)
  ):
  email = form_data.username
  password = form_data.password

  user = service.authenticate_user(email,password) 

  token = create_access_token(user.id)

  return {
    "access_token" : token,
    "token_type": "bearer"
  }