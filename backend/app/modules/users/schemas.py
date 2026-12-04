from pydantic import EmailStr ,Field, BaseModel , ConfigDict
from datetime import datetime

class UserCreate(BaseModel):
  email : EmailStr = Field(max_length=254)
  password : str = Field(min_length=8,max_length=128)
  model_config = ConfigDict(extra='forbid')


class UserRead(BaseModel):
  id : int
  email : EmailStr
  role : str
  is_active : bool
  created_at : datetime
  model_config = ConfigDict(from_attributes=True)