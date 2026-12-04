from fastapi import APIRouter , Depends , status
from .service import UserService
from .dependencies import get_user_service
from .schemas import UserRead , UserCreate

users_router = APIRouter() 


@users_router.post("/auth/register",response_model=UserRead,status_code=status.HTTP_201_CREATED)
def register_user(
  user : UserCreate,
  service : UserService = Depends(get_user_service)
):
  return service.register_user(user)