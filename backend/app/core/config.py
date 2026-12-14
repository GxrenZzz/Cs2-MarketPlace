from pydantic_settings import BaseSettings, SettingsConfigDict 
from typing import Literal
from pydantic import Field , SecretStr , EmailStr

class Settings(BaseSettings):
  DATABASE_URL:str

  TEST_DATABASE_URL:str | None = None

  DEBUG : bool = False

  JWT_SECRET_KEY: SecretStr = Field(min_length=64)

  JWT_ALGORITHM : Literal["HS256"] = "HS256"

  ACCESS_TOKEN_EXPIRE_MINUTES : int = Field(default=30,gt=0)
  
  model_config = SettingsConfigDict(env_file = ".env")

  ADMIN_EMAIL : EmailStr | None = None

  ADMIN_PASSWORD : SecretStr | None = Field(
    default=None,
    min_length=8,
    max_length=128
  )


settings = Settings() 